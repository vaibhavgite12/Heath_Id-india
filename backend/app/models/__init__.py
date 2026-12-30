from app.database.base import Base
from app.models.auth import EmailVerificationToken, PasswordResetToken, Permission, RefreshToken, Role, RolePermission, User
from app.models.profiles import DoctorAvailability, DoctorProfile, DoctorVerification, EmergencyContact, PatientProfile
from app.models.history import (Allergy, FamilyMedicalHistory, Hospitalization, MedicalCondition, MedicalHistory,
                                PatientAllergy, Surgery, Vaccination)
from app.models.reports import AIAnalysis, AIAnalysisParameter, MedicalReport, ReportCategory
from app.models.care import Appointment, Consultation, Medication, Prescription, PrescriptionItem
from app.models.reminders import MedicationSchedule, Reminder, ReminderDeliveryLog
from app.models.consent import PatientConsent, ReportAccessGrant, ReportAccessLog
from app.models.system import (AuditLog, MonthlyHealthReport, Notification, NotificationPreference, SecurityEvent,
                               SystemSetting, UserDevice)
