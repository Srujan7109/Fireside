from fastapi.testclient import TestClient

from app.main import app


def test_tick_requires_job_secret():
    client = TestClient(app)
    assert client.post("/api/jobs/tick").status_code == 403
    assert client.post("/api/jobs/tick", headers={"X-Job-Secret": "wrong"}).status_code == 403
