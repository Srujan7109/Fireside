import os


AUTH_MODE = os.getenv("AUTH_MODE", "stub")
STUB_ORGANIZER_HEADER = "X-Organizer-Id"
_cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
CORS_ORIGINS = [origin.strip() for origin in _cors_origins.split(",") if origin.strip()]


class Settings:
    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "local")
        self.app_base_url = os.getenv("APP_BASE_URL", "http://localhost:5173")
        self.storage_backend = os.getenv("STORAGE_BACKEND", "memory")
        self.email_backend = os.getenv("EMAIL_BACKEND", "console")
        self.auth_mode = AUTH_MODE
        self.cors_origins = CORS_ORIGINS
