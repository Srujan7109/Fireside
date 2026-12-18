import os

from fastapi import APIRouter, Depends, Header, HTTPException

from app.api.deps import get_clock, get_event_service, get_repo
from app.notifications.factory import get_email_sender
from app.services.reminder_service import ReminderService

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/tick")
def tick(x_job_secret: str | None = Header(None, alias="X-Job-Secret"),
         events=Depends(get_event_service), repo=Depends(get_repo),
         sender=Depends(get_email_sender), clock=Depends(get_clock)):
    if x_job_secret != os.getenv("JOB_SECRET", "dev-secret"):
        raise HTTPException(status_code=403, detail="Invalid job secret.")
    closed = events.close_due_events()
    reminders = ReminderService(repo, sender=sender, clock=clock).send_due_reminders()
    return {"closed_events": closed, "reminders_sent": reminders}
