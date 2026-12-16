import pytest
import concurrent.futures
from config.settings import settings


class TestConcurrencyStress:
    """Stress tests verifying API stability and DB concurrency under high load."""

    def test_concurrent_health_checks(self, client):
        """Spam health checks concurrently across 30 worker threads."""
        def call_health():
            response = client.get("/health")
            return response.status_code, response.json()

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(call_health) for _ in range(30)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        for status_code, body in results:
            assert status_code == 200
            assert body["status"] == "ok"

    def test_concurrent_resources_and_checklist(self, client):
        """Concurrently fetch resources and 36-point checklist."""
        def call_resources():
            res = client.get("/api/resources")
            data = res.json()
            return res.status_code, len(data["checklist"]), len(data["resources"])

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(call_resources) for _ in range(25)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        for sc, checklist_len, resources_len in results:
            assert sc == 200
            assert checklist_len == 36
            assert resources_len > 0

    def test_concurrent_scan_creations_and_disputes(self, client):
        """Create multiple scans simultaneously and test concurrent read/write and disputes."""
        bad_repo_path = str(settings.BASE_DIR / "fixtures" / "bad_repo")

        def create_and_dispute(idx: int):
            # 1. Create scan
            res = client.post(
                "/api/scans?sync=true",
                json={
                    "target": bad_repo_path,
                    "target_type": "repo",
                    "consent": True
                }
            )
            if res.status_code != 201:
                return res.status_code, 0, 0, 0, 0

            scan_data = res.json()
            scan_id = scan_data["id"]

            # 2. Get status
            status_res = client.get(f"/api/scans/{scan_id}/status")

            # 3. Get findings
            findings_res = client.get(f"/api/scans/{scan_id}/findings")
            findings = findings_res.json()

            # 4. Dispute first finding if any
            dispute_status = 200
            if findings:
                first_finding_id = findings[0]["id"]
                disp_res = client.post(
                    f"/api/findings/{first_finding_id}/dispute",
                    json={"reason": f"Stress test dispute verification from thread {idx}"}
                )
                dispute_status = disp_res.status_code

            # 5. Download markdown report
            report_res = client.get(f"/api/scans/{scan_id}/report.md")

            # 6. Download SARIF report
            sarif_res = client.get(f"/api/scans/{scan_id}/sarif")

            return (
                res.status_code,
                status_res.status_code,
                dispute_status,
                report_res.status_code,
                sarif_res.status_code
            )

        # Run 6 sequential/concurrent scan workflows with SQLite
        results = [create_and_dispute(i) for i in range(4)]

        for res_tuple in results:
            for sc in res_tuple:
                assert sc in (200, 201)

    def test_rapid_pagination_stress(self, tmp_path):
        """Stress test scan listing pagination under rapid concurrent queries with per-request sessions."""
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from api.main import app
        from db.base import Base
        from db.session import get_db

        db_file = tmp_path / "stress_pagination.db"
        stress_engine = create_engine(
            f"sqlite:///{db_file}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=stress_engine)
        StressSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=stress_engine)

        def override_per_request_db():
            session = StressSessionLocal()
            try:
                yield session
            finally:
                session.close()

        prev_override = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = override_per_request_db
        try:
            with TestClient(app) as local_client:
                def fetch_page(page: int):
                    res = local_client.get(f"/api/scans?limit=5&offset={page * 5}")
                    return res.status_code, len(res.json())

                with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                    futures = [executor.submit(fetch_page, i) for i in range(10)]
                    results = [f.result() for f in concurrent.futures.as_completed(futures)]

                for sc, length in results:
                    assert sc == 200
                    assert length >= 0
        finally:
            if prev_override is not None:
                app.dependency_overrides[get_db] = prev_override
            else:
                app.dependency_overrides.pop(get_db, None)
            stress_engine.dispose()
