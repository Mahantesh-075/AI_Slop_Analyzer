from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from api.dependencies import get_db
from api.schemas.scan import ScanCreate, ScanRead, ScanStatus
from db.models.scan import Scan
from engine.security.ssrf_validator import validate_url_safety

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.post("", response_model=ScanRead, status_code=status.HTTP_201_CREATED)
def create_scan(payload: ScanCreate, db: Session = Depends(get_db)):
    """
    Initiate a new scan.
    Enforces:
    1. Consent checkbox confirmation (Hard constraint 6).
    2. HTTPS URL requirement and SSRF validation (Hard constraint 4).
    3. Passive analysis job queueing.
    """
    if not payload.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent required: You must confirm ownership or authorized permission to scan this target."
        )

    # Perform thorough SSRF validation
    is_safe, error_reason, resolved_ips = validate_url_safety(payload.target)
    if not is_safe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Safety validation failed: {error_reason}"
        )

    # Create scan record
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

    # Note: In worker integration (Phase 2), enqueue celery task here
    return scan


@router.get("/{scan_id}", response_model=ScanRead)
def get_scan(scan_id: str, db: Session = Depends(get_db)):
    """Retrieve full details of a specific scan."""
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan with ID '{scan_id}' not found."
        )
    return scan


@router.get("/{scan_id}/status", response_model=ScanStatus)
def get_scan_status(scan_id: str, db: Session = Depends(get_db)):
    """Lightweight polling endpoint to check scan status and progress."""
    scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan with ID '{scan_id}' not found."
        )
    return scan


@router.get("", response_model=List[ScanRead])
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
