"""views and reference data (roles, permissions, report categories). No patient data.

Revision ID: 0002
Revises: 0001
"""
import os
import uuid

import sqlalchemy as sa
from alembic import context, op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

OUR_TABLES = set(['allergies', 'medical_conditions', 'medications', 'permissions', 'report_categories', 'roles', 'role_permissions', 'users', 'audit_logs', 'doctor_profiles', 'email_verification_tokens', 'notification_preferences', 'notifications', 'password_reset_tokens', 'patient_profiles', 'refresh_tokens', 'security_events', 'system_settings', 'user_devices', 'appointments', 'doctor_availability', 'doctor_verifications', 'emergency_contacts', 'family_medical_history', 'hospitalizations', 'medical_history', 'medical_reports', 'monthly_health_reports', 'patient_allergies', 'patient_consents', 'surgeries', 'vaccinations', 'ai_analyses', 'consultations', 'report_access_grants', 'report_access_logs', 'ai_analysis_parameters', 'prescriptions', 'prescription_items', 'medication_schedules', 'reminders', 'reminder_delivery_logs'])

NS = uuid.UUID("6f1c2a40-5b1e-4e7a-9c3d-2f8a7b9d0e11")


def _id(kind: str, name: str) -> str:
    return str(uuid.uuid5(NS, f"{kind}:{name}"))  # same ID on every installation


ROLES = {"patient": "Owns their medical record", "doctor": "Clinician; needs verification and consent",
         "admin": "Manages accounts; no automatic access to medical content"}
PERMISSIONS = {
    "own_record:read": ["patient"], "own_record:write": ["patient"], "consent:manage": ["patient"],
    "appointment:book": ["patient"], "patient_record:read": ["doctor"], "consultation:write": ["doctor"],
    "prescription:write": ["doctor"], "ai_analysis:review": ["doctor"], "availability:manage": ["doctor"],
    "user:manage": ["admin"], "doctor:verify": ["admin"], "role:manage": ["admin"],
    "audit:read": ["admin"], "settings:manage": ["admin"],
}
CATEGORIES = ["Blood Test", "Urine Test", "Radiology", "Cardiology", "Pathology", "Discharge Summary",
              "Prescription Scan", "Vaccination Record", "Other"]

VIEWS = {
    "v_active_consents": """
        SELECT c.id AS consent_id, c.patient_id, p.medical_id, c.doctor_id, c.can_view_history,
               c.can_view_all_reports, c.can_view_prescriptions, c.granted_at, c.expires_at
        FROM patient_consents c
        JOIN patient_profiles p ON p.id = c.patient_id AND p.deleted_at IS NULL
        JOIN doctor_profiles d ON d.id = c.doctor_id AND d.deleted_at IS NULL
        WHERE c.status = 'active' AND c.expires_at > UTC_TIMESTAMP(6) AND d.verification_status = 'verified'
    """,
    "v_monthly_report_counts": """
        SELECT patient_id, DATE_SUB(DATE(uploaded_at), INTERVAL DAYOFMONTH(uploaded_at) - 1 DAY) AS month,
               category_id, COUNT(*) AS report_count
        FROM medical_reports WHERE deleted_at IS NULL
        GROUP BY patient_id, month, category_id
    """,
    "v_monthly_reminder_completion": """
        SELECT r.patient_id, DATE_SUB(DATE(l.scheduled_for), INTERVAL DAYOFMONTH(l.scheduled_for) - 1 DAY) AS month,
               r.reminder_type,
               COUNT(DISTINCT l.reminder_id, l.scheduled_for) AS due_count,
               COUNT(DISTINCT CASE WHEN l.user_response = 'completed'
                     THEN CONCAT(l.reminder_id, '|', l.scheduled_for) END) AS completed_count
        FROM reminder_delivery_logs l JOIN reminders r ON r.id = l.reminder_id
        GROUP BY r.patient_id, month, r.reminder_type
    """,
}


def _table(name, *cols):
    return sa.table(name, *[sa.column(c, sa.String()) for c in cols])


def upgrade() -> None:
    op.bulk_insert(_table("roles", "id", "name", "description"),
                   [{"id": _id("role", n), "name": n, "description": d} for n, d in ROLES.items()])
    op.bulk_insert(_table("permissions", "id", "code"),
                   [{"id": _id("perm", c), "code": c} for c in PERMISSIONS])
    op.bulk_insert(_table("role_permissions", "role_id", "permission_id"),
                   [{"role_id": _id("role", r), "permission_id": _id("perm", c)}
                    for c, roles in PERMISSIONS.items() for r in roles])
    op.bulk_insert(_table("report_categories", "id", "name"),
                   [{"id": _id("category", n), "name": n} for n in CATEGORIES])
    for name, body in VIEWS.items():
        op.execute(sa.text(f"CREATE SQL SECURITY INVOKER VIEW {name} AS {body.strip()}"))


def _refuse_if_data() -> None:
    """Checked here, before the first step: MySQL cannot roll back a half-finished downgrade."""
    if context.is_offline_mode():
        raise RuntimeError("Offline downgrade is disabled: it cannot check for data.")
    if os.getenv("ALLOW_DESTRUCTIVE_DOWNGRADE") == "1":
        return
    bind = op.get_bind()
    seeded = {"alembic_version", "roles", "permissions", "role_permissions", "report_categories"}
    filled = [t for t in sa.inspect(bind).get_table_names()
              if t in OUR_TABLES and t not in seeded and bind.execute(sa.text(f"SELECT 1 FROM `{t}` LIMIT 1")).first()]
    if filled:
        raise RuntimeError(f"Refusing to downgrade, data exists in: {', '.join(filled)}")


def downgrade() -> None:
    _refuse_if_data()
    for name in VIEWS:
        op.execute(f"DROP VIEW IF EXISTS {name}")
    # Fails safely (foreign keys) if users or reports still use these rows.
    for table, kind, names in (("report_categories", "category", CATEGORIES),
                               ("permissions", "perm", PERMISSIONS), ("roles", "role", ROLES)):
        ids = ", ".join(f"'{_id(kind, n)}'" for n in names)
        op.execute(f"DELETE FROM {table} WHERE id IN ({ids})")
