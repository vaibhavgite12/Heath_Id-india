import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.health import DatabaseHealth

router = APIRouter(tags=["health"])
log = logging.getLogger(__name__)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/health/db", response_model=DatabaseHealth)
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        revision = db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except SQLAlchemyError as exc:
        log.error("Database health check failed: %s", type(exc).__name__)
        raise HTTPException(503, "Database unavailable") from None
    return DatabaseHealth(status="ok", migration=revision)
