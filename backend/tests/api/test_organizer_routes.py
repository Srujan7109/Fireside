from datetime import datetime, timedelta, timezone
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.main import app
from app.repositories.memory import InMemoryRepository
from tests.api.conftest import signup_and_login


@pytest.fixture
def client():
    import os
    os.environ["APP_ENV"] = "local"
    os.environ["DEV_FIXED_OTP"] = "123456"
    memory = InMemoryRepository()

    class SnapshotRepository:
        def __getattr__(self, name):
            return getattr(memory, name)

        def get_event(self, event_id):
            return deepcopy(memory.get_event(event_id))

    repo = SnapshotRepository()
    app.dependency_overrides[deps.get_repo] = lambda: repo
    app.dependency_overrides[deps.get_event_service] = lambda: deps.EventService(repo)
    app.dependency_overrides[deps.get_participant_service] = lambda: deps.ParticipantService(repo)
    app.dependency_overrides[deps.get_restriction_service] = lambda: deps.RestrictionService(repo)
    app.dependency_overrides[deps.get_draw_service] = lambda: deps.DrawService(repo)
    app.dependency_overrides[deps.get_recovery_service] = lambda: deps.RecoveryService(repo)
    with TestClient(app) as test_client:
        yield test_client, repo
    app.dependency_overrides.clear()


def headers(client, owner="organizer-1"):
    email = f"{owner}@example.test"
    return signup_and_login(client, owner, email, owner.replace("organizer", "+1555000"))


def create(client, owner="organizer-1"):
    auth = headers(client, owner)
    now = datetime.now(timezone.utc)
    response = client.post("/api/events", headers=auth, json={
        "name": "Holiday exchange", "budget": 25,
        "registration_deadline": (now + timedelta(days=1)).isoformat(),
        "dispatch_deadline": (now + timedelta(days=2)).isoformat(),
        "exchange_date": (now + timedelta(days=3)).isoformat(),
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_organizer_flow_and_allowlisted_outputs(client):
    c, repo = client
    auth = headers(c)
    event = create(c)
    event_id = event["id"]
    opened = c.post(f"/api/events/{event_id}/open", headers=auth)
    assert opened.status_code == 200, opened.text
    for seat_index in range(1, 4):
        invite = c.post(f"/api/events/{event_id}/seats/{seat_index}/invite", headers=auth,
                        json={"name": f"Guest {seat_index}", "email": f"a{seat_index}@example.test"})
        assert invite.status_code == 200, invite.text
        participant_auth = signup_and_login(c, f"Guest {seat_index}", f"guest{seat_index}@example.test",
                                            f"+1555000000{seat_index}")
        claim = c.post("/api/invites/claim", headers=participant_auth, json={"token": invite.json()["invite_token"]})
        assert claim.status_code == 200, claim.text
        registered = c.post(f"/api/events/{event_id}/me/register", headers=participant_auth,
                            json={"full_name": f"Guest {seat_index}"})
        assert registered.status_code == 200, registered.text
    assert "invite_token" not in c.get(f"/api/events/{event_id}", headers=auth).text
    assert c.get(f"/api/events/{event_id}/participants", headers=auth).json()[0].keys() == {"id", "name", "email", "status", "registered"}
    assert c.post(f"/api/events/{event_id}/close", headers=auth).status_code == 200
    assert c.post(f"/api/events/{event_id}/validate", headers=auth).status_code == 200
    draw = c.post(f"/api/events/{event_id}/draw", headers={**auth, "Idempotency-Key": "draw-1"})
    assert draw.status_code in (200, 422)
    assert "recipient" not in draw.text.lower()
    assert "_notify_givers" not in draw.text
    for path in ("", "/summary", "/participants", "/restrictions", "/audit", "/recovery"):
        assert "_notify_givers" not in c.get(f"/api/events/{event_id}{path}", headers=auth).text


def test_other_organizer_is_forbidden(client):
    c, _ = client
    auth = headers(c)
    event = create(c)
    other_auth = headers(c, "organizer-2")
    assert c.get(f"/api/events/{event['id']}", headers=other_auth).status_code == 403


def test_draw_requires_idempotency_key(client):
    c, _ = client
    auth = headers(c)
    event = create(c)
    response = c.post(f"/api/events/{event['id']}/draw", headers=auth)
    assert response.status_code == 400
