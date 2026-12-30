"""Version 1 API router aggregation."""
from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.allergies import router as allergies_router
from app.api.v1.auth import router as auth_router
from app.api.v1.consents import router as consents_router
from app.api.v1.doctors import router as doctors_router
from app.api.v1.emergency_contacts import router as emergency_contacts_router
from app.api.v1.hospitalizations import router as hospitalizations_router
from app.api.v1.medical_history import router as medical_history_router
from app.api.v1.patients import router as patients_router
from app.api.v1.reminders import router as reminders_router
from app.api.v1.reports import router as reports_router
from app.api.v1.surgeries import router as surgeries_router
from app.api.v1.vaccinations import router as vaccinations_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(patients_router)
api_v1_router.include_router(consents_router)
api_v1_router.include_router(doctors_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(emergency_contacts_router)
api_v1_router.include_router(medical_history_router)
api_v1_router.include_router(allergies_router)
api_v1_router.include_router(surgeries_router)
api_v1_router.include_router(hospitalizations_router)
api_v1_router.include_router(vaccinations_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(reminders_router)
