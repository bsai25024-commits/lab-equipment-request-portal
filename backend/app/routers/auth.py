from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.config import settings
from app.dependencies import get_current_user, get_db, require_admin
from app.models import User
from app.responses import success_response
from app.schemas import (
    ChangePasswordRequest,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/v1", tags=["Authentication & Users"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered",
        )

    new_user = User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role="student",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return success_response(
        message="User registered successfully",
        data=UserOut.model_validate(new_user).model_dump(mode="json"),
        status_code=status.HTTP_201_CREATED,
    )


@router.post("/auth/login")
def login_user(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})

    resp = success_response(
        message="Login successful",
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "user": UserOut.model_validate(user).model_dump(mode="json"),
        },
    )
    resp.set_cookie(
        key="token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return resp


@router.post("/auth/logout")
def logout_user():
    resp = success_response(message="Logged out successfully")
    resp.delete_cookie(
        key="token",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/",
    )
    return resp


@router.post("/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return success_response(message="Password changed successfully")


@router.get("/auth/me")
def get_my_profile(current_user: User = Depends(get_current_user)):
    return success_response(
        message="Authenticated user profile",
        data=UserOut.model_validate(current_user).model_dump(mode="json"),
    )


@router.get("/users")
def list_all_users(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.id.asc()).all()
    serialized_users = [
        UserOut.model_validate(u).model_dump(mode="json") for u in users
    ]
    return success_response(
        message="Users retrieved successfully",
        data=serialized_users,
    )
