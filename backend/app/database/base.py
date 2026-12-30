import uuid
from datetime import datetime

from sqlalchemy import MetaData, text
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}

GUID = mysql.CHAR(36, charset="ascii", collation="ascii_bin")
UTCDateTime = mysql.DATETIME(fsp=6)
NOW = text("CURRENT_TIMESTAMP(6)")  # the connection forces time_zone = +00:00


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)

    def __init_subclass__(cls, **kwargs):
        if "__tablename__" in cls.__dict__:
            args = cls.__dict__.get("__table_args__", ())
            cls.__table_args__ = (*args, {
                "mysql_engine": "InnoDB",
                "mysql_charset": "utf8mb4",
                "mysql_collate": "utf8mb4_0900_ai_ci",
            })
        super().__init_subclass__(**kwargs)


class UUIDPk:
    id: Mapped[str] = mapped_column(GUID, primary_key=True, default=lambda: str(uuid.uuid4()), sort_order=-10)


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=NOW, sort_order=90)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        server_default=text("CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)"),
        sort_order=91,
    )


class SoftDelete:
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, sort_order=92)
