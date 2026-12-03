import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import EquipmentRequest, User  # noqa: F401
from app.security import hash_password


def init_db_and_seed_admin():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully: users, equipment_requests")

    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if existing_admin:
            print(f"Admin user already exists: {settings.ADMIN_EMAIL}")
            return

        admin_user = User(
            full_name="Lab Administrator",
            email=settings.ADMIN_EMAIL,
            hashed_password=hash_password(settings.ADMIN_PASSWORD),
            role="admin",
        )
        db.add(admin_user)
        db.commit()
        print(f"Seeded admin user: {settings.ADMIN_EMAIL}")
    finally:
        db.close()


if __name__ == "__main__":
    init_db_and_seed_admin()
