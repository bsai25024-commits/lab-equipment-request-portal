from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import EquipmentRequest, User
from app.responses import success_response
from app.schemas import (
    EquipmentRequestCreate,
    EquipmentRequestOut,
    EquipmentRequestStatusUpdate,
)
from app.security import decrypt_field, encrypt_field

router = APIRouter(prefix="/api/v1/requests", tags=["Equipment Requests"])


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


@router.post("", status_code=status.HTTP_201_CREATED)
def create_equipment_request(
    payload: EquipmentRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    encrypted_student_id = encrypt_field(payload.student_id.strip())

    new_request = EquipmentRequest(
        user_id=current_user.id,
        student_id_encrypted=encrypted_student_id,
        equipment_name=payload.equipment_name.strip(),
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
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    req = db.query(EquipmentRequest).filter(EquipmentRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment request not found",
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
    