from fastapi.testclient import TestClient

from app.main import app


def test_invite_token_in_query_string_is_ignored() -> None:
    response = TestClient(app).get("/api/events/event-1/me/assignment?token=secret")
    assert response.status_code == 401


def test_participant_routes_are_registered() -> None:
    paths = app.openapi()["paths"]
    assert "/api/events/{event_id}/me" in paths
    assert "/api/events/{event_id}/me/register" in paths
    assert "/api/events/{event_id}/me/registration" in paths
    assert "/api/events/{event_id}/me/restrictions" in paths
    assert "/api/events/{event_id}/me/candidates" in paths
    assert "/api/events/{event_id}/me/withdraw" in paths
    assert "/api/events/{event_id}/me/assignment" in paths
    assert "/api/events/{event_id}/me/gift-status" in paths
    assert "/api/events/{event_id}/me/incoming-status" in paths
    assert "/api/events/{event_id}/me/confirm-received" in paths
