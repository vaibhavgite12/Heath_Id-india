import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.health import router as health_router
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.exceptions import AppError

log = logging.getLogger(__name__)

app = FastAPI(
    title="MediVault AI API",
    version="0.1.0",
    description="AI-Based Medical History Management System Backend API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(AppError)
def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
        headers=exc.headers,
    )


@app.exception_handler(SQLAlchemyError)
def handle_sqlalchemy_error(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
    log.error("Unhandled database error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal database error occurred"},
    )


app.include_router(health_router)
app.include_router(api_v1_router)
