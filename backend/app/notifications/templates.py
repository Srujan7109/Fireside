from app.notifications.base import EmailMessage


def otp_email(name: str, code: str) -> EmailMessage:
    return EmailMessage("", "Your Secret Santa sign-in code", f"Hi {name},\n\nYour verification code is {code}. It expires in 10 minutes.")


def invite(name: str, event_name: str, budget: float, currency: str, deadline: str, invite_url: str) -> EmailMessage:
    return EmailMessage("", f"You're invited to {event_name}",
        f"Hi {name},\n\nYou're invited to {event_name}. Budget: {currency} {budget}. Register by {deadline}: {invite_url}")


def reminder(name: str, event_name: str, deadline: str, hours_left: int, invite_url: str) -> EmailMessage:
    return EmailMessage("", f"Reminder: {event_name}",
        f"Hi {name},\n\nPlease register for {event_name} by {deadline}. There are {hours_left} hours left: {invite_url}\nUse your original invite link to register.")


def registration_confirmed(name: str, event_name: str) -> EmailMessage:
    return EmailMessage("", f"Registration confirmed: {event_name}",
        f"Hi {name},\n\nYour registration for {event_name} is confirmed.")


def assignments_ready(name: str, event_name: str, app_url: str) -> EmailMessage:
    return EmailMessage("", f"Assignments are ready: {event_name}",
        f"Hi {name},\n\nAssignments for {event_name} are ready. Sign in to view yours: {app_url}")


def recovery_update(name: str, event_name: str, app_url: str) -> EmailMessage:
    return EmailMessage("", f"Event update: {event_name}",
        f"Hi {name},\n\nThere is an update to {event_name}. Sign in to view it: {app_url}")


def withdrawal_ack(name: str, event_name: str) -> EmailMessage:
    return EmailMessage("", f"Withdrawal confirmed: {event_name}",
        f"Hi {name},\n\nYour withdrawal from {event_name} is confirmed.")
