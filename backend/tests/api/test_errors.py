import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.api.deps import get_invite_token, get_organizer_id
from app.api.errors import register_exception_handlers
from app.core.errors import (
    AppError,
    ConflictError,
    DuplicateError,
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    ValidationError,
)


@pytest.mark.parametrize(
    ("error_type", "status", "code"),
    [
        (ValidationError, 422, "validation_error"),
        (NotFoundError, 404, "not_found"),
        (ForbiddenError, 403, "forbidden"),
        (ConflictError, 409, "conflict"),
        (DuplicateError, 409, "duplicate"),
        (InvalidTransitionError, 409, "invalid_transition"),
        (AppError, 400, "application_error"),
    ],
)
def test_application_error_mapping(error_type, status, code):
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise")
    def raise_error():
        raise error_type("expected message")

    response = TestClient(app).get("/raise")
    assert response.status_code == status
    assert response.json() == {"error": code, "message": "expected message"}


def test_unhandled_error_is_generic():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise")
    def raise_error():
        raise RuntimeError("secret internals")

    response = TestClient(app, raise_server_exceptions=False).get("/raise")
    assert response.status_code == 500
    assert response.json() == {
        "error": "internal_server_error",
        "message": "An unexpected error occurred.",
    }
    assert "secret internals" not in response.text


@pytest.mark.parametrize("dependency, header", [(get_organizer_id, "X-Organizer-Id"), (get_invite_token, "X-Invite-Token")])
def test_missing_auth_headers_return_401(dependency, header):
    app = FastAPI()

    @app.get("/protected")
    def protected(request: Request):
        return {"value": dependency(request)}

    response = TestClient(app).get("/protected")
    assert response.status_code == 401
