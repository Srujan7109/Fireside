"""Seed a registration-open demo event through the local HTTP API."""

from datetime import datetime, timedelta, timezone
import os

import httpx


API_URL = "http://localhost:8000"
OTP = os.environ.get("DEV_FIXED_OTP", "")
PEOPLE = [
    ("Asha", "asha@example.test", "12 Maple Street", "Books and tea"),
    ("Ben", "ben@example.test", "8 Cedar Avenue", "Board games"),
    ("Chitra", "chitra@example.test", "31 River Road", "Art supplies"),
    ("Dev", "dev@example.test", "5 Hill Lane", "Coffee gear"),
    ("Esha", "esha@example.test", "19 Garden Walk", "Plants"),
    ("Farid", "farid@example.test", "44 Lake View", "Cooking tools"),
]
AVATARS = [
    {"face": "round", "skin": "#f5d5b7", "hair": "long", "hairColor": "#49332d", "outfitColor": "#17644d", "accessory": "scarf", "expression": "smile"},
    {"face": "oval", "skin": "#e9b991", "hair": "short", "hairColor": "#241b18", "outfitColor": "#b83d4c", "accessory": "glasses", "expression": "laugh"},
    {"face": "heart", "skin": "#d99b72", "hair": "curly", "hairColor": "#9e453b", "outfitColor": "#385c8a", "accessory": "none", "expression": "smile"},
    {"face": "round", "skin": "#b97750", "hair": "wavy", "hairColor": "#242424", "outfitColor": "#d6a741", "accessory": "santa hat", "expression": "calm"},
    {"face": "oval", "skin": "#8c563c", "hair": "bun", "hairColor": "#514b82", "outfitColor": "#945b89", "accessory": "scarf", "expression": "laugh"},
    {"face": "heart", "skin": "#603b32", "hair": "short", "hairColor": "#eee0c8", "outfitColor": "#e78858", "accessory": "glasses", "expression": "smile"},
]


def request(client: httpx.Client, method: str, path: str, **kwargs) -> dict:
    response = client.request(method, path, **kwargs)
    response.raise_for_status()
    return response.json()


def create_account(client: httpx.Client, person: tuple[str, str, str, str], avatar: dict) -> str:
    name, email, _, _ = person
    phone = f"+1555000{PEOPLE.index(person) + 1:04d}"
    request(client, "POST", "/api/auth/signup", json={"full_name": name, "email": email, "phone": phone})
    token = request(client, "POST", "/api/auth/verify", json={"email": email, "code": OTP})["token"]
    headers = {"Authorization": f"Bearer {token}"}
    request(client, "PUT", "/api/auth/me", headers=headers,
            json={"full_name": name, "phone": phone, "avatar": avatar})
    return token


def main() -> None:
    if not OTP:
        raise SystemExit("Set DEV_FIXED_OTP to the local API's six-digit fixed OTP before seeding.")
    now = datetime.now(timezone.utc)
    dates = {key: (now + timedelta(days=days)).isoformat() for key, days in (
        ("registration_deadline", 10), ("dispatch_deadline", 12), ("exchange_date", 14))}
    with httpx.Client(base_url=API_URL, timeout=20.0) as client:
        tokens = [create_account(client, person, AVATARS[i]) for i, person in enumerate(PEOPLE)]
        organizer = {"Authorization": f"Bearer {tokens[0]}"}
        event = request(client, "POST", "/api/events", headers=organizer, json={
            "name": "Secret Santa Couch Room", "budget": 30, "theme": "couch", "seat_count": 6, **dates,
        })
        event_id = event["id"]
        request(client, "POST", f"/api/events/{event_id}/open", headers=organizer)
        request(client, "POST", f"/api/events/{event_id}/seats/1/take", headers=organizer)
        request(client, "POST", f"/api/events/{event_id}/me/register", headers=organizer, json={
            "full_name": PEOPLE[0][0], "phone": "+15550000001", "address": PEOPLE[0][2], "wishlist": PEOPLE[0][3],
        })

        for index, (name, email, address, wishlist) in enumerate(PEOPLE[1:], start=2):
            invite = request(client, "POST", f"/api/events/{event_id}/seats/{index}/invite",
                             headers=organizer, json={"name": name, "email": email})
            participant_headers = {"Authorization": f"Bearer {tokens[index - 1]}"}
            request(client, "POST", "/api/invites/claim", headers=participant_headers,
                    json={"token": invite["invite_token"]})
            request(client, "POST", f"/api/events/{event_id}/me/register", headers=participant_headers,
                    json={"full_name": name, "phone": f"+1555000{index:04d}", "address": address, "wishlist": wishlist})

        participants = request(client, "GET", f"/api/events/{event_id}/participants", headers=organizer)
        by_name = {row["name"]: row["id"] for row in participants}
        request(client, "POST", f"/api/events/{event_id}/restrictions", headers=organizer,
                json={"a": by_name["Asha"], "b": by_name["Ben"], "mutual": True})

    print(f"Event ID: {event_id}")
    for _, email, _, _ in PEOPLE:
        print(f"{email}")


if __name__ == "__main__":
    main()
