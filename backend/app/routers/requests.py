from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import EquipmentInventory, EquipmentRequest, User
from app.responses import success_response
from app.schemas import (
    EquipmentRequestCreate,
    EquipmentRequestOut,
    EquipmentRequestStatusUpdate,
)
from app.security import decrypt_field, encrypt_field

router = APIRouter(prefix="/api/v1/requests", tags=["Equipment Requests"])

DEFAULT_STOCK_LIMIT = 10
DEFAULT_LAB_ITEMS = [
    "Cisco 2960 Switch",
    "Oscilloscope",
    "Raspberry Pi 4 Kit",
    "Arduino Uno Kit",
    "Digital Multimeter",
]


class InventoryUpsert(BaseModel):
    equipment_name: str = Field(..., min_length=2, max_length=150)
    total_quantity: int = Field(..., ge=1, le=10)


def _ensure_default_inventory(db: Session) -> None:
    if db.query(EquipmentInventory).count() == 0:
        for name in DEFAULT_LAB_ITEMS:
            db.add(EquipmentInventory(equipment_name=name, total_quantity=DEFAULT_STOCK_LIMIT))
        db.commit()


def _get_status_quantity(
    db: Session,
    equipment_name: str,
    statuses: tuple[str, ...],
    exclude_request_id: Optional[int] = None,
) -> int:
    query = db.query(func.coalesce(func.sum(EquipmentRequest.quantity), 0)).filter(
        func.lower(EquipmentRequest.equipment_name) == equipment_name.strip().lower(),
        EquipmentRequest.status.in_(statuses),
    )
    if exclude_request_id is not None:
        query = query.filter(EquipmentRequest.id != exclude_request_id)
    return int(query.scalar() or 0)


def _serialize_request(req: EquipmentRequest) -> dict:
    try:
        decrypted_student_id = decrypt_field(req.student_id_encrypted)
    except Exception:
        decrypted_student_id = "[decryption-error]"

    out = EquipmentRequestOut(
        id=req.id,
        user_id=req.user_id,
        student_id=decrypted_student_id,
        equipment_name=req.equipment_name,
        quantity=req.quantity,
        purpose=req.purpose,
        status=req.status,
        created_at=req.created_at,
        requester_name=req.owner.full_name if req.owner else None,
        requester_email=req.owner.email if req.owner else None,
    )
    return out.model_dump(mode="json")


@router.get("/inventory")
def get_equipment_inventory(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_default_inventory(db)
    items = db.query(EquipmentInventory).order_by(EquipmentInventory.equipment_name.asc()).all()
    payload = []
    for item in items:
        approved_qty = _get_status_quantity(db, item.equipment_name, ("approved",))
        pending_qty = _get_status_quantity(db, item.equipment_name, ("pending",))
        reserved_qty = approved_qty + pending_qty
        available = max(item.total_quantity - reserved_qty, 0)
        payload.append(
            {
                "id": item.id,
                "equipment_name": item.equipment_name,
                "total_quantity": item.total_quantity,
                "approved_quantity": approved_qty,
                "pending_quantity": pending_qty,
                "available_quantity": available,
            }
        )
    return success_response(
        message="Equipment inventory retrieved successfully",
        data=payload,
    )


@router.put("/inventory")
def update_equipment_inventory(
    payload: InventoryUpsert,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    clean_name = payload.equipment_name.strip()
    item = (
        db.query(EquipmentInventory)
        .filter(func.lower(EquipmentInventory.equipment_name) == clean_name.lower())
        .first()
    )
    reserved_qty = _get_status_quantity(db, clean_name, ("approved", "pending"))
    if payload.total_quantity < reserved_qty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot set limit below {reserved_qty} active (approved + pending) unit(s).",
        )

    if not item:
        item = EquipmentInventory(equipment_name=clean_name, total_quantity=payload.total_quantity)
        db.add(item)
    else:
        item.equipment_name = clean_name
        item.total_quantity = payload.total_quantity

    db.commit()
    db.refresh(item)
    return success_response(
        message=f"Stock limit updated for {item.equipment_name} ({item.total_quantity} max)",
        data={
            "id": item.id,
            "equipment_name": item.equipment_name,
            "total_quantity": item.total_quantity,
            "available_quantity": item.total_quantity - reserved_qty,
        },
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_equipment_request(
    payload: EquipmentRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot submit equipment requests; use the admin dashboard to manage approvals.",
        )

    _ensure_default_inventory(db)
    inv_item = (
        db.query(EquipmentInventory)
        .filter(func.lower(EquipmentInventory.equipment_name) == payload.equipment_name.strip().lower())
        .first()
    )
    if not inv_item:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select a valid equipment item from the dropdown list.",
        )

    approved_qty = _get_status_quantity(db, inv_item.equipment_name, ("approved",))
    pending_qty = _get_status_quantity(db, inv_item.equipment_name, ("pending",))
    available = max(inv_item.total_quantity - (approved_qty + pending_qty), 0)

    if payload.quantity < 1 or payload.quantity > available or payload.quantity > DEFAULT_STOCK_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot request {payload.quantity} unit(s) of '{inv_item.equipment_name}'. "
                f"Only {available} of {inv_item.total_quantity} available "
                f"({approved_qty} approved, {pending_qty} pending)."
            ),
        )

    encrypted_student_id = encrypt_field(payload.student_id.strip())

    new_request = EquipmentRequest(
        user_id=current_user.id,
        student_id_encrypted=encrypted_student_id,
        equipment_name=inv_item.equipment_name,
        quantity=payload.quantity,
        purpose=payload.purpose.strip(),
        status="pending",
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return success_response(
        message="Equipment request submitted successfully",
        data=_serialize_request(new_request),
        status_code=status.HTTP_201_CREATED,
    )


@router.get("/my")
def get_my_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    my_requests = (
        db.query(EquipmentRequest)
        .filter(EquipmentRequest.user_id == current_user.id)
        .order_by(EquipmentRequest.created_at.desc())
        .all()
    )
    return success_response(
        message="Your equipment requests retrieved successfully",
        data=[_serialize_request(req) for req in my_requests],
    )


@router.get("")
def get_all_requests(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(EquipmentRequest)
    if status_filter:
        query = query.filter(EquipmentRequest.status == status_filter.lower())

    all_requests = query.order_by(EquipmentRequest.created_at.desc()).all()
    return success_response(
        message="All equipment requests retrieved successfully",
        data=[_serialize_request(req) for req in all_requests],
    )


@router.get("/{request_id}")
def get_request_by_id(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(EquipmentRequest).filter(EquipmentRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment request not found",
        )

    if current_user.role != "admin" and req.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this equipment request",
        )

    return success_response(
        message="Equipment request retrieved successfully",
        data=_serialize_request(req),
    )


@router.patch("/{request_id}/status")
def update_request_status(
    request_id: int,
    payload: EquipmentRequestStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(EquipmentRequest).filter(EquipmentRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment request not found",
        )

    if current_user.role != "admin":
        if req.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this equipment request",
            )
        if req.status != "approved" or payload.status != "returned":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Students can only return equipment that is currently approved.",
            )

    if payload.status == "approved":
        inv_item = (
            db.query(EquipmentInventory)
            .filter(func.lower(EquipmentInventory.equipment_name) == req.equipment_name.strip().lower())
            .first()
        )
        max_stock = inv_item.total_quantity if inv_item else DEFAULT_STOCK_LIMIT
        other_active = _get_status_quantity(
            db, req.equipment_name, ("approved", "pending"), exclude_request_id=req.id
        )
        available = max(max_stock - other_active, 0)
        if req.quantity > available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot approve: only {available} of {max_stock} '{req.equipment_name}' unit(s) available.",
            )

    req.status = payload.status
    db.commit()
    db.refresh(req)

    return success_response(
        message=f"Equipment request marked as {payload.status}",
        data=_serialize_request(req),
    )


@router.delete("/{request_id}")
def delete_equipment_request(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(EquipmentRequest).filter(EquipmentRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment request not found",
        )

    if current_user.role != "admin":
        if req.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this equipment request",
            )
        if req.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending requests can be cancelled by students",
            )

    db.delete(req)
    db.commit()

    return success_response(
        message="Equipment request deleted successfully",
        data={"id": request_id},
    )

