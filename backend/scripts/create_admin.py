"""Create the first administrator. The password is typed at a prompt, never stored in code."""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.models import AuditLog, Role, User  # noqa: E402

email = input("Admin email: ").strip().lower()
password = getpass.getpass("Password (12+ characters): ")
if "@" not in email or len(password) < 12 or password != getpass.getpass("Repeat password: "):
    sys.exit("Invalid email, short password, or passwords do not match.")

db = next(get_db())
if db.scalar(select(User).where(User.email == email)):
    sys.exit("A user with this email already exists.")
role = db.scalar(select(Role).where(Role.name == "admin"))
if role is None:
    sys.exit("Admin role missing. Run: alembic upgrade head")
user = User(role_id=role.id, email=email, password_hash=hash_password(password), status="active",
            email_verified_at=func.utc_timestamp(6))
db.add(user)
db.flush()
db.add(AuditLog(actor_user_id=user.id, action="admin.created", entity_type="user", entity_id=user.id))
db.commit()
print("Admin created.")
