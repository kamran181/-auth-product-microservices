class ProblemException(Exception):
    """Base exception rendered as an RFC 7807 Problem Details response."""

    status_code: int = 500
    type_: str = "about:blank"

    def __init__(self, detail: str, *, type_: str | None = None, status_code: int | None = None) -> None:
        self.detail = detail
        if type_ is not None:
            self.type_ = type_
        if status_code is not None:
            self.status_code = status_code
        super().__init__(detail)


class UnauthorizedException(ProblemException):
    status_code = 401
    type_ = "https://errors.example.com/unauthorized"


class ForbiddenException(ProblemException):
    status_code = 403
    type_ = "https://errors.example.com/forbidden"


class NotFoundException(ProblemException):
    status_code = 404
    type_ = "https://errors.example.com/not-found"


class ConflictException(ProblemException):
    status_code = 409
    type_ = "https://errors.example.com/conflict"


class RateLimitException(ProblemException):
    status_code = 429
    type_ = "https://errors.example.com/rate-limited"


class UnprocessableEntityException(ProblemException):
    status_code = 422
    type_ = "https://errors.example.com/validation-error"
