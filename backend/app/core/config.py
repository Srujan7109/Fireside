import os


class Settings:
    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "local")
        self.storage_backend = os.getenv("STORAGE_BACKEND", "memory")
        self.email_backend = os.getenv("EMAIL_BACKEND", "console")
