import logging
import time
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from app import models  # noqa: F401
from app.database import Base, engine
from app.responses import error_response, success_response
from app.routers import auth, requests, system

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("lab_portal")

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Lab Equipment Request Portal",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    client_ip = request.client.host if request.client else "unknown"
    x_real_ip = request.headers.get("x-real-ip", "-")
    x_forwarded_for = request.headers.get("x-forwarded-for", "-")
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info(
        "%s %s -> %d (%.2fms) | client=%s | x-real-ip=%s | x-forwarded-for=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        client_ip,
        x_real_ip,
        x_forwarded_for,
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    formatted_errors = [
        {
            "field": ".".join(str(part) for part in err.get("loc", [])),
            "message": err.get("msg", "Invalid value"),
        }
        for err in exc.errors()
    ]
    return error_response(
        message="Validation error",
        errors=formatted_errors,
        status_code=400,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return error_response(
        message=str(exc.detail),
        errors=None,
        status_code=exc.status_code,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return error_response(
        message="Internal server error",
        errors=None,
        status_code=500,
    )


app.include_router(system.router)
app.include_router(auth.router)
app.include_router(requests.router)


@app.get("/api/v1/ping")
def ping():
    return success_response(message="pong", data={"status": "running"})
