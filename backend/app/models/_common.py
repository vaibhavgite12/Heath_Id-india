"""Shared column helpers. ON UPDATE is always RESTRICT: UUID keys never change."""
from sqlalchemy import Enum, ForeignKey, ForeignKeyConstraint
from sqlalchemy.orm import mapped_column

from app.database.base import GUID


def fk(target: str, ondelete: str = "RESTRICT", **kw):
    return mapped_column(GUID, ForeignKey(target, ondelete=ondelete, onupdate="RESTRICT"), **kw)


def composite_fk(name: str, columns: list[str], table: str, refs: list[str], ondelete="RESTRICT"):
    return ForeignKeyConstraint(
        columns, [f"{table}.{r}" for r in refs], name=name, ondelete=ondelete, onupdate="RESTRICT"
    )


def enum(name: str, *values: str):
    return Enum(*values, name=name, validate_strings=True)
