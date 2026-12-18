"""Create a registration-open Secret Santa event for the local demo."""

from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import httpx


API_URL = "http://localhost:8000"
APP_URL = "http://localhost:5173"
ORGANIZER_ID = "org1"
PARTICIPANTS = [
    ("Asha", "asha@example.test", "12 Maple Street", "Books, tea"),
    ("Ben", "ben@example.test", "8 Cedar Avenue", "Board games"),
    ("Chitra", "chitra@example.test", "31 River Road", "Art supplies"),
    ("Dev", "dev@example.test", "5 Hill Lane", "Coffee gear"),
    ("Esha", "esha@example.test", "19 Garden Walk", "Plants"),
    ("Farid", "farid@example.test", "44 Lake View", "Cooking tools"),
]


def main() -> None:
    organizer_headers = {"X-Organizer-Id": ORGANIZER_ID}
    now = datetime.now(timezone.utc)
    dates = {
        "registration_deadline": (now + timedelta(days=10)).isoformat(),
        "dispatch_deadline": (now + timedelta(days=12)).isoformat(),
        "exchange_date": (now + timedelta(days=14)).isoformat(),
    }

    with httpx.Client(base_url=API_URL, timeout=15.0) as client:
        event_response = client.post(
            "/api/events",
            headers=organizer_headers,
            json={
                "name": "Secret Santa Demo",
                "budget": 30,
                **dates,
            },
        )
        event_response.raise_for_status()
        event_id = event_response.json()["id"]

        response = client.post(f"/api/events/{event_id}/open", headers=organizer_headers)
        response.raise_for_status()

        tokens: dict[str, str] = {}
        for name, email, address, wishlist in PARTICIPANTS:
            invite_response = client.post(
                f"/api/events/{event_id}/invite",
                headers=organizer_headers,
                json={"name": name, "email": email},
            )
            invite_response.raise_for_status()
            token = invite_response.json()["invite_token"]
            register_response = client.post(
                "/api/me/register",
                headers={"X-Invite-Token": token},
                json={"full_name": name, "Address": address, "Wishlist": wishlist},
            )
            register_response.raise_for_status()
            tokens[name] = token

        participants_response = client.get(
            f"/api/events/{event_id}/participants", headers=organizer_headers
        )
        participants_response.raise_for_status()
        participant_ids = {row["name"]: row["id"] for row in participants_response.json()}
        restriction_response = client.post(
            f"/api/events/{event_id}/restrictions",
            headers=organizer_headers,
            json={"a": participant_ids["Asha"], "b": participant_ids["Ben"], "mutual": True},
        )
        restriction_response.raise_for_status()

    print(f"Event ID: {event_id}")
    for name, *_ in PARTICIPANTS:
        print(f"{name}: {APP_URL}/join?token={quote(tokens[name])}")


if __name__ == "__main__":
    main()
