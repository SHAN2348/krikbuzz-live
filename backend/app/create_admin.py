"""Create or promote the admin from ADMIN_EMAIL and ADMIN_PASSWORD in .env."""
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_engine
from app.models import User
from app.security import hash_password

settings = get_settings()
email = settings.admin_email.strip().lower()
if not email or len(settings.admin_password) < 12:
    sys.exit("Set ADMIN_EMAIL and ADMIN_PASSWORD (12+ characters) in .env first.")

with Session(get_engine()) as db:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, name="Admin")
        db.add(user)
    user.role = "admin"
    user.password_hash = hash_password(settings.admin_password)
    db.commit()
print("Admin ready:", email)
