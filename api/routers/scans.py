from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from api.dependencies import get_db
from api.schemas.scan import ScanCreate, ScanRead, ScanStatus
from api.schemas.finding import FindingRead, FindingDispute
from db.models.scan import Scan, ScanPage
from db.models.finding import Finding
from engine.security.ssrf_validator import validate_url_safety
from engine.runner import ScanExecutionEngine
from engine.evaluator import EvaluatedFinding

router = APIRouter(tags=["scans"])

# Global scan runner instance
scan_engine = ScanExecutionEngine()
SEVERITY_POINTS = {"critical": 15, "high": 8, "medium": 4, "low": 1}


def execute_scan(scan_id: str, target: str, target_type: str, db: Session):
    """Execute scan and persist findings & scores on the given DB session."""
    try:
        scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
        if not scan:
            return

        scan.status = "analyzing"
        db.commit()

        if target_type == "url":
            score_result, findings, report_md, pages_count = scan_engine.scan_url(target)
        else:
            score_result, findings, report_md, pages_count = scan_engine.scan_repo(target)

        scan.score = score_result.overall_score
        scan.band = score_result.band
        scan.confidence = score_result.confidence
        scan.pages_analyzed = pages_count
        scan.total_pages = pages_count
        scan.status = "done"
        scan.completed_at = datetime.now()

        # Persist findings
        for f in findings:
            db_finding = Finding(
                scan_id=scan.id,
                rule_id=f.rule_id,
                category=f.category,
                severity=f.severity,
                location=f.location,
                evidence=f.evidence,
                fix_template_id=f.fix_template_id,
                why_it_matters=f.why_it_matters,
                suggested_fix=f.suggested_fix
            )
            db.add(db_finding)

        db.commit()
    except Exception as e:
        scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
        if scan:
            scan.status = "failed"
            scan.error_message = str(e)
            db.commit()


def execute_scan_background_task(scan_id: str, target: str, target_type: str):
    """Background task to run scan execution with a fresh session."""
    from db.session import SessionLocal
    db = SessionLocal()
    try:
        execute_scan(scan_id, target, target_type, db)
    finally:
        db.close()


@router.post("/api/scans", response_model=ScanRead, status_code=status.HTTP_201_CREATED)
def create_scan(
    payload: ScanCreate,
    background_tasks: BackgroundTasks,
    sync: bool = Query(False, description="Run synchronously for tests or immediate response"),
    db: Session = Depends(get_db)
):
    """
    Initiate a new scan.
    Enforces consent confirmation (Hard Constraint 6) and SSRF safety (Hard Constraint 4).
    """
    if not payload.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent required: You must confirm ownership or authorized permission to scan this target."
        )

    # Perform SSRF check if target is a network URL
    if payload.target.startswith("https://"):
        is_safe, error_reason, resolved_ips = validate_url_safety(payload.target)
        if not is_safe:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Safety validation failed: {error_reason}"
            )

    scan = Scan(
        target=payload.target,
        target_type=payload.target_type,
        status="queued",
        has_consent=True,
        pages_analyzed=0,
        total_pages=0
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    if sync:
        execute_scan(scan.id, scan.target, scan.target_type, db)
        db.refresh(scan)
    else:
        background_tasks.add_task(execute_scan_background_task, scan.id, scan.target, scan.target_type)

    return scan


@router.get("/api/scans/{scan_id}", response_model=ScanRead)
def get_scan(scan_id: str, db: Session = Depends(get_db)):
    """Retrieve full details of a specific scan."""
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Scan with ID '{scan_id}' not found.")
    return scan


@router.get("/api/scans/{scan_id}/status", response_model=ScanStatus)
def get_scan_status(scan_id: str, db: Session = Depends(get_db)):
    """Lightweight polling endpoint to check scan status and progress."""
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Scan with ID '{scan_id}' not found.")
    return scan


@router.get("/api/scans/{scan_id}/report.md")
def download_markdown_report(scan_id: str, db: Session = Depends(get_db)):
    """Generate and return the full downloadable Markdown report (PRD Section 9)."""
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Scan with ID '{scan_id}' not found.")

    findings_db = db.execute(select(Finding).where(Finding.scan_id == scan_id)).scalars().all()

    # Reconstruct EvaluatedFinding objects
    eval_findings = []
    for f in findings_db:
        eval_findings.append(
            EvaluatedFinding(
                rule_id=f.rule_id,
                title=f.rule_id,
                category=f.category,
                severity=f.severity,
                points=SEVERITY_POINTS.get(f.severity.lower(), 1),
                location=f.location,
                evidence=f.evidence,
                why_it_matters=f.why_it_matters or "",
                suggested_fix=f.suggested_fix or "",
                fix_example="",
                fix_effort="S",
                fix_template_id=f.fix_template_id
            )
        )

    score_result = scan_engine.scorer.score(
        findings=eval_findings,
        pages_analyzed=scan.pages_analyzed,
        total_pages_planned=max(1, scan.total_pages)
    )

    report_md = scan_engine.report_generator.generate_report(
        target=scan.target,
        target_type=scan.target_type,
        score_result=score_result,
        findings=eval_findings,
        pages_analyzed=scan.pages_analyzed,
        total_pages=scan.total_pages
    )

    filename = f"slop-report-{datetime.now().strftime('%Y%m%d')}.md"
    return PlainTextResponse(
        content=report_md,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/api/scans/{scan_id}/sarif")
def download_sarif_report(scan_id: str, db: Session = Depends(get_db)):
    """Generate and return SARIF 2.1.0 output for GitHub code scanning (PRD Section 11, FR-10)."""
    from engine.sarif import generate_sarif_report
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Scan with ID '{scan_id}' not found.")

    findings_db = db.execute(select(Finding).where(Finding.scan_id == scan_id)).scalars().all()
    eval_findings = [
        EvaluatedFinding(
            rule_id=f.rule_id,
            title=f.rule_id,
            category=f.category,
            severity=f.severity,
            points=SEVERITY_POINTS.get(f.severity.lower(), 1),
            location=f.location,
            evidence=f.evidence,
            why_it_matters=f.why_it_matters or "",
            suggested_fix=f.suggested_fix or "",
            fix_example="",
            fix_effort="S",
            fix_template_id=f.fix_template_id
        )
        for f in findings_db
    ]

    sarif_json = generate_sarif_report(eval_findings, scan.target)
    return sarif_json


@router.get("/api/scans/{scan_id}/findings", response_model=List[FindingRead])
def list_scan_findings(
    scan_id: str,
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Retrieve structured findings with optional category and severity filtering."""
    query = select(Finding).where(Finding.scan_id == scan_id)
    if category:
        query = query.where(Finding.category == category.lower())
    if severity:
        query = query.where(Finding.severity == severity.lower())

    findings = db.execute(query).scalars().all()
    return findings


@router.post("/api/findings/{finding_id}/dispute")
def dispute_finding(finding_id: str, payload: FindingDispute, db: Session = Depends(get_db)):
    """Record a false positive dispute on a finding (PRD Section 16)."""
    finding = db.execute(select(Finding).where(Finding.id == finding_id)).scalar_one_or_none()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Finding with ID '{finding_id}' not found.")

    finding.disputed = True
    finding.dispute_reason = payload.reason
    db.commit()

    return {
        "status": "disputed",
        "finding_id": finding_id,
        "reason": payload.reason,
        "message": "Dispute logged successfully. Thank you for helping calibrate our rule engine."
    }


@router.get("/api/scans", response_model=List[ScanRead])
def list_scans(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """List recent scans with pagination."""
    scans = db.execute(
        select(Scan).order_by(desc(Scan.created_at)).offset(offset).limit(limit)
    ).scalars().all()
    return scans
