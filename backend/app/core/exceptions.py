"""Domain exceptions mapped to safe HTTP error responses."""


class AppError(Exception):
    """Base application error carrying an HTTP status code and safe user message."""

    def __init__(self, status_code: int, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.headers = headers


class BadRequestError(AppError):
    def __init__(self, message: str):
        super().__init__(400, message)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(401, message, headers={"WWW-Authenticate": "Bearer"})


class AuthorizationError(AppError):
    def __init__(self, message: str = "You do not have permission to perform this action"):
        super().__init__(403, message)


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(404, message)


class ConflictError(AppError):
    def __init__(self, message: str):
        super().__init__(409, message)
