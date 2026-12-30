"""Read-only: shows whether the database exists and what is in it. Changes nothing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, text  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.models import Base  # noqa: E402

s = get_settings()
engine = create_engine(s.database_url("information_schema"))
with engine.connect() as c:
    print("MySQL version:", c.scalar(text("SELECT VERSION()")))
    exists = c.scalar(text("SELECT COUNT(*) FROM SCHEMATA WHERE SCHEMA_NAME=:n"), {"n": s.db_name})
    if not exists:
        print(f"Database {s.db_name} does not exist (or this user cannot see it).")
        sys.exit(0)
    rows = c.execute(text("SELECT TABLE_NAME, TABLE_TYPE FROM TABLES WHERE TABLE_SCHEMA=:n ORDER BY 1"),
                     {"n": s.db_name}).all()
    print(f"Database {s.db_name} exists with {len(rows)} tables/views.")
    for name, kind in rows:
        if kind == "BASE TABLE":
            quoted = f"`{s.db_name}`.`{name.replace('`', '``')}`"
            count = c.execute(text(f"SELECT COUNT(*) FROM {quoted}")).scalar()
            clash = "  <-- same name as a MediVault table" if name in Base.metadata.tables else ""
            print(f"  {name}: {count} rows{clash}")
        else:
            print(f"  {name}: view")
