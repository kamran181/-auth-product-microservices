from pydantic import BaseModel


class ProblemDetail(BaseModel):
    detail: str
    type: str
    status: int


class PaginatedResponse(BaseModel):
    total_count: int
    page: int
    page_size: int
