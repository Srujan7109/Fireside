import os

from app.repositories.memory import InMemoryRepository
from app.repositories.base import Repository

_repository: Repository | None = None


def get_repository() -> Repository:
    global _repository
    backend = os.getenv("STORAGE_BACKEND", "memory")
    if backend != "memory":
        raise ValueError(f"Unsupported STORAGE_BACKEND: {backend}")
    if _repository is None:
        _repository = InMemoryRepository()
    return _repository
