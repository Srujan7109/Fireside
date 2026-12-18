from datetime import datetime, timedelta, timezone
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.main import app
from app.repositories.memory import InMemoryRepository


@pytest.fixture
def client():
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


def headers(owner="organizer-1"):
    return {"X-Organizer-Id": owner}


def create(client, owner="organizer-1"):
    now = datetime.now(timezone.utc)
    response = client.post("/api/events", headers=headers(owner), json={
        "name": "Holiday exchange", "budget": 25,
        "registration_deadline": (now + timedelta(days=1)).isoformat(),
        "dispatch_deadline": (now + timedelta(days=2)).isoformat(),
        "exchange_date": (now + timedelta(days=3)).isoformat(),
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_organizer_flow_and_allowlisted_outputs(client):
    c, repo = client
    event = create(c)
    event_id = event["id"]
    opened = c.post(f"/api/events/{event_id}/open", headers=headers())
    assert opened.status_code == 200, opened.text
    invite = c.post(f"/api/events/{event_id}/invite", headers=headers(), json={"name": "A", "email": "a@example.test"})
    assert invite.status_code == 200
    token = invite.json()["invite_token"]
    assert token
    assert "invite_token" not in c.get(f"/api/events/{event_id}", headers=headers()).text
    assert c.get(f"/api/events/{event_id}/participants", headers=headers()).json()[0].keys() == {"id", "name", "email", "status", "registered"}
    assert c.post(f"/api/events/{event_id}/close", headers=headers()).status_code == 200
    assert c.post(f"/api/events/{event_id}/validate", headers=headers()).status_code == 200
    draw = c.post(f"/api/events/{event_id}/draw", headers={**headers(), "Idempotency-Key": "draw-1"})
    assert draw.status_code in (200, 422)
    assert "recipient" not in draw.text.lower()
    assert "_notify_givers" not in draw.text
    for path in ("", "/summary", "/participants", "/restrictions", "/audit", "/recovery"):
        assert "_notify_givers" not in c.get(f"/api/events/{event_id}{path}", headers=headers()).text


def test_other_organizer_is_forbidden(client):
    c, _ = client
    event = create(c)
    assert c.get(f"/api/events/{event['id']}", headers=headers("organizer-2")).status_code == 403


def test_draw_requires_idempotency_key(client):
    c, _ = client
    event = create(c)
    response = c.post(f"/api/events/{event['id']}/draw", headers=headers())
    assert response.status_code == 400
