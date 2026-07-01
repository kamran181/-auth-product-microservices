from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import ProblemException
from app.core.logging import configure_logging, get_logger
from app.routers import categories, health, products

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("product_service_starting")
    yield
    logger.info("product_service_stopping")


app = FastAPI(title="Product Service", version="1.0.0", lifespan=lifespan)

app.include_router(products.router)
app.include_router(categories.router)
app.include_router(health.router)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@app.exception_handler(ProblemException)
async def problem_exception_handler(request: Request, exc: ProblemException) -> JSONResponse:
    if exc.status_code in (401, 403):
        logger.warning(
            "auth_failure",
            path=request.url.path,
            ip=_client_ip(request),
            status=exc.status_code,
            detail=exc.detail,
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "type": exc.type_, "status": exc.status_code},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation failed",
            "type": "https://errors.example.com/validation-error",
            "status": status.HTTP_422_UNPROCESSABLE_ENTITY,
            "errors": jsonable_encoder(exc.errors()),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "type": "https://errors.example.com/internal-error",
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
    )
