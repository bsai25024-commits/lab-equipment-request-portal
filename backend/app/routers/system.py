import socket
from fastapi import APIRouter, Request
from app.config import settings
from app.database import check_db_connection
from app.responses import success_response

router = APIRouter(prefix="/api/v1", tags=["System"])


@router.get("/health")
def health_check():
    db_connected = check_db_connection()
    return success_response(
        message="System health status",
        data={
            "status": "ok" if db_connected else "degraded",
            "hostname": socket.gethostname(),
            "server_ip": settings.SERVER_IP,
            "database": db_connected,
        },
    )


@router.get("/whoami")
def whoami(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    x_real_ip = request.headers.get("x-real-ip")
    x_forwarded_for = request.headers.get("x-forwarded-for")
    is_local = client_ip in ("127.0.0.1", "::1", "localhost", settings.SERVER_IP)
    return success_response(
        message="Client network identity",
        data={
            "client_ip": client_ip,
            "x_real_ip": x_real_ip,
            "x_forwarded_for": x_forwarded_for,
            "server_ip": settings.SERVER_IP,
            "access_type": "local" if is_local else "remote",
            "server_hostname": socket.gethostname(),
        },
    )
