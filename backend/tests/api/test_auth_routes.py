import os

from fastapi.testclient import TestClient

from app.api import deps
from app.main import app
from app.repositories.memory import InMemoryRepository


def test_signup_login_profile_and_logout():
    os.environ["APP_ENV"] = "local"
    os.environ["DEV_FIXED_OTP"] = "123456"
    repo = InMemoryRepository()
    app.dependency_overrides[deps.get_repo] = lambda: repo
    try:
        with TestClient(app) as client:
            signup = client.post("/api/auth/signup", json={"full_name": "Sam", "email": "Sam@Example.test", "phone": "+1 (555) 0100"})
            assert signup.status_code == 200
            verify = client.post("/api/auth/verify", json={"email": "sam@example.test", "code": "123456"})
            assert verify.status_code == 200
            token = verify.json()["token"]
            auth = {"Authorization": f"Bearer {token}"}
            assert client.get("/api/auth/me", headers=auth).json()["email"] == "sam@example.test"
            updated = client.put("/api/auth/me", headers=auth, json={"full_name": "Samuel", "phone": "+15550101", "avatar": {"shape": "star"}})
            assert updated.status_code == 200
            assert updated.json()["avatar"] == {"shape": "star"}
            assert client.post("/api/auth/logout", headers=auth).status_code == 200
            assert client.get("/api/auth/me", headers=auth).status_code == 401
            assert client.post("/api/auth/login", json={"email": "missing@example.test"}).json() == {"status": "ok"}
    finally:
        app.dependency_overrides.clear()
