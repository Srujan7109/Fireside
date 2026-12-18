class AppError(Exception):
    """Base class for application errors."""


class InvalidTransitionError(AppError):
    """Raised when an event state change is not allowed."""


class ValidationError(AppError):
    """Raised when input fails domain validation."""


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""


class ForbiddenError(AppError):
    """Raised when an operation is not permitted."""


class ConflictError(AppError):
    """Raised when a stored version does not match the expected version."""


class DuplicateError(AppError):
    """Raised when an item with the same identity already exists."""
