from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.routes_organizer import router as organizer_router
from app.api.routes_participant import router as participant_router
from app.api.routes_jobs import router as jobs_router
from app.api.routes_auth import router as auth_router
from app.core.config import CORS_ORIGINS

app = FastAPI()
app.include_router(organizer_router)
app.include_router(auth_router)
app.include_router(participant_router)
app.include_router(jobs_router)
register_exception_handlers(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
