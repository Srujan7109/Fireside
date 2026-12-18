from app.notifications import templates


def test_assignment_notifications_contain_no_recipient_data() -> None:
    secret = "recipient-secret@example.com"
    for message in (
        templates.assignments_ready("Alex", "Winter Exchange", "http://localhost:5173"),
        templates.recovery_update("Alex", "Winter Exchange", "http://localhost:5173"),
    ):
        assert secret not in message.body_text
        assert "recipient" not in message.body_text.lower()
        assert "wishlist" not in message.body_text.lower()


def test_invite_and_confirmation_templates_include_expected_details() -> None:
    invitation = templates.invite("Alex", "Winter Exchange", 25, "USD", "Dec 1", "/invite")
    confirmation = templates.registration_confirmed("Alex", "Winter Exchange")

    assert "USD 25" in invitation.body_text
    assert "/invite" in invitation.body_text
    assert "confirmed" in confirmation.body_text
