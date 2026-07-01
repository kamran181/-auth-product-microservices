from pydantic import BaseModel


class ProblemDetail(BaseModel):
    detail: str
    type: str
    status: int
