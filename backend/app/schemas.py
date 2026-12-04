from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class EquipmentRequestCreate(BaseModel):
    student_id: str = Field(..., min_length=3, max_length=50)
    equipment_name: str = Field(..., min_length=2, max_length=150)
    quantity: int = Field(default=1, ge=1, le=50)
    purpose: str = Field(..., min_length=5, max_length=1000)


class EquipmentRequestStatusUpdate(BaseModel):
    status: Literal["approved", "rejected", "returned"]


class EquipmentRequestOut(BaseModel):
    id: int
    user_id: int
    student_id: str
    equipment_name: str
    quantity: int
    purpose: str
    status: str
    created_at: Optional[datetime] = None
    requester_name: Optional[str] = None
    requester_email: Optional[str] = None
