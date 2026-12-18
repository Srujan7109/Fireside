from fastapi.testclient import TestClient

from app.main import app


def test_invite_token_in_query_string_is_ignored() -> None:
    response = TestClient(app).get("/api/me/assignment?token=secret")
    assert response.status_code == 401


def test_participant_routes_are_registered() -> None:
    paths = {route.path for route in app.routes}
    assert "/api/me" in paths
    assert "/api/me/register" in paths
    assert "/api/me/registration" in paths
    assert "/api/me/restrictions" in paths
    assert "/api/me/candidates" in paths
    assert "/api/me/withdraw" in paths
    assert "/api/me/assignment" in paths
    assert "/api/me/gift-status" in paths
    assert "/api/me/incoming-status" in paths
    assert "/api/me/confirm-received" in paths
