from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.engine.verifier import verify_assignments
from app.main import app
from app.repositories.memory import InMemoryRepository
from tests.api.conftest import signup_and_login


@pytest.fixture
def api():
    import os
    os.environ["APP_ENV"] = "local"
    os.environ["DEV_FIXED_OTP"] = "123456"
    _auth.clear()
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
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


_auth = {}


def org(c, owner="organizer-1"):
    if owner not in _auth:
        email = f"{owner}@example.test"
        _auth[owner] = signup_and_login(c, owner, email, owner.replace("organizer", "+1555000"))
    return _auth[owner]


def new_event(c, suffix="one"):
    now = datetime.now(timezone.utc)
    response = c.post("/api/events", headers=org(c), json={
        "name": f"Exchange {suffix}", "budget": 25,
        "registration_deadline": (now + timedelta(days=1)).isoformat(),
        "dispatch_deadline": (now + timedelta(days=2)).isoformat(),
        "exchange_date": (now + timedelta(days=3)).isoformat(),
    })
    assert response.status_code == 200, response.text
    return response.json()["id"]


def invite(c, event_id, i):
    r = c.post(f"/api/events/{event_id}/seats/{i + 1}/invite", headers=org(c),
               json={"name": f"Guest {i}", "email": f"g{i}@example.test"})
    assert r.status_code == 200, r.text
    auth = signup_and_login(c, f"Guest {i}", f"guest{i}@example.test", f"+1555111000{i}")
    claim = c.post("/api/invites/claim", headers=auth, json={"token": r.json()["invite_token"]})
    assert claim.status_code == 200, claim.text
    return auth


def test_organizer_response_allowlist_and_auth_boundaries(api):
    c = api
    eid = new_event(c)
    assert c.post(f"/api/events/{eid}/open", headers=org(c)).status_code == 200
    participants = [invite(c, eid, i) for i in range(6)]
    for i, participant_auth in enumerate(participants):
        registered = c.post(f"/api/events/{eid}/me/register", headers=participant_auth,
                            json={"full_name": f"Guest {i}", "address": f"Address {i}", "wishlist": f"Wishlist {i}"})
        assert registered.status_code == 200, registered.text
    # Every organizer operation's successful JSON is checked for sensitive values.
    requests = [
        ("GET", f"/api/events/{eid}", None), ("GET", "/api/events", None),
        ("GET", f"/api/events/{eid}/summary", None), ("GET", f"/api/events/{eid}/participants", None),
        ("GET", f"/api/events/{eid}/restrictions", None), ("GET", f"/api/events/{eid}/audit", None),
        ("GET", f"/api/events/{eid}/recovery", None),
    ]
    secrets = [f"Address {i}" for i in range(6)] + [f"Wishlist {i}" for i in range(6)]
    for method, path, body in requests:
        response = c.request(method, path, headers=org(c), json=body)
        if response.status_code == 200:
            for secret in secrets:
                assert secret not in response.text
            assert "recipient" not in response.text.lower()
    participant_path = f"/api/events/{eid}/me/assignment"
    assert c.get(participant_path, headers=participants[0]).status_code == 403
    outsider = signup_and_login(c, "Outsider", "outsider@example.test", "+15559990000")
    assert c.get(f"/api/events/{eid}", headers=outsider).status_code == 403
    assert c.get(participant_path, headers=org(c)).status_code == 403


def test_invite_token_is_scoped_to_its_event(api):
    c = api
    first, second = new_event(c, "first"), new_event(c, "second")
    assert c.post(f"/api/events/{first}/open", headers=org(c)).status_code == 200
    assert c.post(f"/api/events/{second}/open", headers=org(c)).status_code == 200
    participant_auth = invite(c, first, 1)
    assert c.get(f"/api/events/{first}/me", headers=participant_auth).status_code == 200
    assert c.get(f"/api/events/{second}/me", headers=participant_auth).status_code == 403


def test_draw_requests_race_has_single_winner(api):
    c = api
    eid = new_event(c)
    c.post(f"/api/events/{eid}/open", headers=org(c))
    for i in range(3):
        participant_auth = invite(c, eid, i)
        registration = c.post(f"/api/events/{eid}/me/register", headers=participant_auth,
                              json={"full_name": f"Guest {i}", "address": "Somewhere", "wishlist": "Anything"})
        assert registration.status_code == 200, registration.text
    closed = c.post(f"/api/events/{eid}/close", headers=org(c))
    assert closed.status_code == 200, closed.text
    validated = c.post(f"/api/events/{eid}/validate", headers=org(c))
    assert validated.status_code == 200, validated.text
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda key: c.post(f"/api/events/{eid}/draw", headers={**org(c), "Idempotency-Key": key}), ["race-a", "race-b"]))
    assert sum(r.status_code == 200 for r in results) == 1, [(r.status_code, r.text) for r in results]
    assert all(r.status_code == 200 or r.status_code in (409, 422) for r in results)
