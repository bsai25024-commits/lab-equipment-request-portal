from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="student", nullable=False)  # "student" or "admin"
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    requests = relationship(
        "EquipmentRequest",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class EquipmentInventory(Base):
    __tablename__ = "equipment_inventory"

    id = Column(Integer, primary_key=True, index=True)
    equipment_name = Column(String(150), unique=True, index=True, nullable=False)
    total_quantity = Column(Integer, default=10, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class EquipmentRequest(Base):
    __tablename__ = "equipment_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    student_id_encrypted = Column(Text, nullable=False)  # Fernet ciphertext
    equipment_name = Column(String(150), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    purpose = Column(Text, nullable=False)
    status = Column(String(20), default="pending", nullable=False)  # pending, approved, rejected, returned
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    owner = relationship("User", back_populates="requests")
