# Table documentation

Generated from the models. 42 tables plus `alembic_version`.

## Authentication and roles

### users

Login account for every person; one role each.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| role_id | CHAR(36) | no |  |
| email | VARCHAR(254) | no | unique |
| phone | VARCHAR(20) | yes |  |
| password_hash | VARCHAR(255) | no |  |
| status | ENUM('pending', 'active', 'deactivated', 'locked') | no |  |
| email_verified_at | DATETIME(6) | yes |  |
| last_login_at | DATETIME(6) | yes |  |
| failed_login_count | INTEGER | no |  |
| locked_until | DATETIME(6) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (role_id) → roles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (phone)
- index (role_id)

### roles

patient, doctor, admin.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| name | VARCHAR(50) | no | unique |
| description | VARCHAR(255) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

### permissions

Named actions the API can check.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| code | VARCHAR(100) | no | unique |
| description | VARCHAR(255) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

### role_permissions

Which role has which permission.

| Column | Type | Null | Notes |
|---|---|---|---|
| role_id | CHAR(36) | no | PK |
| permission_id | CHAR(36) | no | PK |

Foreign keys:
- (permission_id) → permissions(id), ON DELETE CASCADE, ON UPDATE RESTRICT
- (role_id) → roles(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (permission_id)

### refresh_tokens

Hashed refresh tokens; logout revokes them.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| family_id | CHAR(36) | no |  |
| revoked_at | DATETIME(6) | yes |  |
| user_agent | VARCHAR(255) | yes |  |
| ip_address | VARCHAR(45) | yes |  |
| token_hash | BINARY(32) | no | unique |
| expires_at | DATETIME(6) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (expires_at)
- index (family_id)
- index (user_id)

### password_reset_tokens

Hashed single-use reset tokens.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| used_at | DATETIME(6) | yes |  |
| token_hash | BINARY(32) | no | unique |
| expires_at | DATETIME(6) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (expires_at)
- index (user_id)

### email_verification_tokens

Hashed single-use verification tokens.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| used_at | DATETIME(6) | yes |  |
| token_hash | BINARY(32) | no | unique |
| expires_at | DATETIME(6) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (expires_at)
- index (user_id)

## Profiles

### patient_profiles

Patient demographics and unique Medical ID.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no | unique |
| medical_id | VARCHAR(20) | no | unique |
| full_name | VARCHAR(150) | no |  |
| date_of_birth | DATE | no |  |
| gender | ENUM('female', 'male', 'other', 'undisclosed') | no |  |
| blood_group | ENUM('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'unknown') | no |  |
| address | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (full_name)

### emergency_contacts

People to call for a patient.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| name | VARCHAR(150) | no |  |
| relationship_to_patient | VARCHAR(50) | no |  |
| phone | MEDIUMBLOB | no | encrypted |
| priority | SMALLINT | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (patient_id)

### doctor_profiles

Professional details of a doctor.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no | unique |
| full_name | VARCHAR(150) | no |  |
| specialization | VARCHAR(100) | no |  |
| qualifications | JSON | no |  |
| experience_years | SMALLINT | no |  |
| medical_council | VARCHAR(150) | no |  |
| registration_number | VARCHAR(60) | no |  |
| hospital_name | VARCHAR(200) | yes |  |
| hospital_address | VARCHAR(500) | yes |  |
| verification_status | ENUM('pending', 'verified', 'rejected', 'suspended') | no |  |
| is_accepting_patients | BOOL | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `experience_years BETWEEN 0 AND 80`
- index (specialization)
- index (verification_status)
- unique (medical_council, registration_number)

### doctor_verifications

History of verification submissions and decisions.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| doctor_id | CHAR(36) | no |  |
| reviewed_by_user_id | CHAR(36) | yes |  |
| status | ENUM('submitted', 'approved', 'rejected', 'revoked') | no |  |
| document_storage_key | VARCHAR(512) | yes |  |
| remarks | VARCHAR(1000) | yes |  |
| reviewed_at | DATETIME(6) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (reviewed_by_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (doctor_id)
- index (reviewed_by_user_id)

### doctor_availability

Weekly bookable hours.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| doctor_id | CHAR(36) | no |  |
| day_of_week | SMALLINT | no |  |
| start_time | TIME | no |  |
| end_time | TIME | no |  |
| timezone | VARCHAR(64) | no |  |
| slot_minutes | SMALLINT | no |  |
| is_active | BOOL | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (doctor_id) → doctor_profiles(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- check `day_of_week BETWEEN 0 AND 6`
- check `end_time > start_time`
- check `slot_minutes BETWEEN 5 AND 240`
- unique (doctor_id, day_of_week, start_time)

## Medical history

### medical_conditions

Catalogue of condition names.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| name | VARCHAR(200) | no | unique |
| icd10_code | VARCHAR(10) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Rules and indexes:
- index (icd10_code)

### medical_history

A patient's diseases, chronic conditions and notes.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| condition_id | CHAR(36) | yes |  |
| recorded_by_user_id | CHAR(36) | no |  |
| entry_type | ENUM('disease', 'chronic_condition', 'medical_note') | no |  |
| status | ENUM('active', 'resolved', 'unknown') | no |  |
| onset_on | DATE | yes |  |
| resolved_on | DATE | yes |  |
| notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (condition_id) → medical_conditions(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (recorded_by_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `resolved_on IS NULL OR onset_on IS NULL OR resolved_on >= onset_on`
- index (condition_id)
- index (patient_id, entry_type, status)
- index (recorded_by_user_id)

### allergies

Catalogue of allergens.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| name | VARCHAR(150) | no | unique |
| category | ENUM('drug', 'food', 'environmental', 'other') | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

### patient_allergies

A patient's allergies and severity.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| allergy_id | CHAR(36) | no |  |
| severity | ENUM('mild', 'moderate', 'severe', 'unknown') | no |  |
| reaction | VARCHAR(500) | yes |  |
| noted_on | DATE | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (allergy_id) → allergies(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (allergy_id)
- unique (patient_id, allergy_id)

### surgeries

Past operations.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| procedure_name | VARCHAR(200) | no |  |
| performed_on | DATE | yes |  |
| hospital_name | VARCHAR(200) | yes |  |
| surgeon_name | VARCHAR(150) | yes |  |
| notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (patient_id)

### hospitalizations

Hospital stays.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| hospital_name | VARCHAR(200) | no |  |
| reason | VARCHAR(500) | no |  |
| admitted_on | DATE | no |  |
| discharged_on | DATE | yes |  |
| notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `discharged_on IS NULL OR discharged_on >= admitted_on`
- index (patient_id)

### vaccinations

Doses received.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| vaccine_name | VARCHAR(150) | no |  |
| dose_number | SMALLINT | yes |  |
| administered_on | DATE | no |  |
| next_due_on | DATE | yes |  |
| provider | VARCHAR(200) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (next_due_on)
- index (patient_id)

### family_medical_history

Conditions among relatives.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| condition_id | CHAR(36) | no |  |
| relation | VARCHAR(50) | no |  |
| age_at_onset | SMALLINT | yes |  |
| notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (condition_id) → medical_conditions(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (condition_id)
- index (patient_id)

## Reports and AI

### report_categories

Report types.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| name | VARCHAR(100) | no | unique |
| description | VARCHAR(255) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

### medical_reports

Metadata and private storage reference of a file.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| category_id | CHAR(36) | no |  |
| uploaded_by_user_id | CHAR(36) | no |  |
| title | VARCHAR(200) | no |  |
| report_date | DATE | yes |  |
| uploaded_at | DATETIME(6) | no |  |
| storage_bucket | VARCHAR(100) | no |  |
| storage_key | VARCHAR(512) | no |  |
| original_filename | VARCHAR(255) | no |  |
| mime_type | VARCHAR(50) | no |  |
| file_size_bytes | BIGINT | no |  |
| sha256 | BINARY(32) | no |  |
| file_metadata | JSON | yes |  |
| status | ENUM('uploaded', 'processing', 'available', 'rejected', 'archived') | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (category_id) → report_categories(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (uploaded_by_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `LOCATE('://', storage_key) = 0`
- check `file_size_bytes > 0`
- check `mime_type IN ('application/pdf','image/jpeg','image/png')`
- index (category_id)
- index (patient_id, report_date)
- index (sha256)
- index (uploaded_by_user_id)
- unique (id, patient_id)
- unique (storage_bucket, storage_key)

### ai_analyses

One AI run on a report, with clinician review state. Informational only.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| report_id | CHAR(36) | no |  |
| status | ENUM('queued', 'processing', 'completed', 'failed') | no |  |
| ocr_text | MEDIUMBLOB | yes | encrypted |
| summary | MEDIUMBLOB | yes | encrypted |
| explanation | MEDIUMBLOB | yes | encrypted |
| model_name | VARCHAR(100) | no |  |
| model_version | VARCHAR(50) | no |  |
| started_at | DATETIME(6) | yes |  |
| completed_at | DATETIME(6) | yes |  |
| error_message | VARCHAR(1000) | yes |  |
| review_status | ENUM('pending', 'approved', 'corrected', 'rejected') | no |  |
| reviewed_by_doctor_id | CHAR(36) | yes |  |
| reviewed_at | DATETIME(6) | yes |  |
| review_notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (report_id) → medical_reports(id), ON DELETE CASCADE, ON UPDATE RESTRICT
- (reviewed_by_doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `review_status = 'pending' OR (reviewed_by_doctor_id IS NOT NULL AND reviewed_at IS NOT NULL)`
- index (report_id)
- index (reviewed_by_doctor_id)
- index (status, created_at)

### ai_analysis_parameters

Extracted values, reference ranges and abnormal flags.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| analysis_id | CHAR(36) | no |  |
| name | VARCHAR(150) | no |  |
| value_numeric | NUMERIC(14, 4) | yes |  |
| value_text | VARCHAR(255) | yes |  |
| unit | VARCHAR(40) | yes |  |
| reference_low | NUMERIC(14, 4) | yes |  |
| reference_high | NUMERIC(14, 4) | yes |  |
| reference_text | VARCHAR(255) | yes |  |
| abnormal_flag | ENUM('normal', 'low', 'high', 'abnormal', 'unknown') | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (analysis_id) → ai_analyses(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- check `reference_low IS NULL OR reference_high IS NULL OR reference_low <= reference_high`
- unique (analysis_id, name)

## Appointments and prescriptions

### appointments

Bookings, cancellation and rescheduling chain.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| doctor_id | CHAR(36) | no |  |
| starts_at | DATETIME(6) | no |  |
| ends_at | DATETIME(6) | no |  |
| status | ENUM('requested', 'confirmed', 'completed', 'cancelled', 'rescheduled', 'no_show') | no |  |
| reason | VARCHAR(500) | yes |  |
| rescheduled_from_id | CHAR(36) | yes | unique |
| cancelled_at | DATETIME(6) | yes |  |
| cancelled_by_user_id | CHAR(36) | yes |  |
| cancellation_reason | VARCHAR(500) | yes |  |
| booked_slot | DATETIME(6) | yes | generated |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (cancelled_by_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (rescheduled_from_id) → appointments(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `ends_at > starts_at`
- index (cancelled_by_user_id)
- index (doctor_id, starts_at)
- index (patient_id, starts_at)
- unique (doctor_id, booked_slot)
- unique (id, patient_id)
- unique (id, patient_id, doctor_id)

### consultations

Visit notes.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| doctor_id | CHAR(36) | no |  |
| appointment_id | CHAR(36) | yes | unique |
| consulted_at | DATETIME(6) | no |  |
| chief_complaint | MEDIUMBLOB | yes | encrypted |
| clinical_notes | MEDIUMBLOB | yes | encrypted |
| follow_up_on | DATE | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (appointment_id, patient_id, doctor_id) → appointments(id, patient_id, doctor_id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (doctor_id)
- index (patient_id, consulted_at)
- unique (id, patient_id, doctor_id)

### prescriptions

Prescription header issued by a doctor.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| doctor_id | CHAR(36) | no |  |
| consultation_id | CHAR(36) | yes |  |
| issued_at | DATETIME(6) | no |  |
| status | ENUM('draft', 'active', 'completed', 'cancelled') | no |  |
| notes | MEDIUMBLOB | yes | encrypted |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (consultation_id, patient_id, doctor_id) → consultations(id, patient_id, doctor_id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (consultation_id)
- index (doctor_id)
- index (patient_id, status)

### prescription_items

One medicine line on a prescription.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| prescription_id | CHAR(36) | no |  |
| medication_id | CHAR(36) | yes |  |
| medicine_name | VARCHAR(200) | no |  |
| dosage | VARCHAR(100) | no |  |
| frequency | VARCHAR(100) | no |  |
| duration_days | SMALLINT | yes |  |
| instructions | VARCHAR(1000) | yes |  |
| start_date | DATE | no |  |
| end_date | DATE | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (medication_id) → medications(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (prescription_id) → prescriptions(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- check `duration_days IS NULL OR duration_days > 0`
- check `end_date IS NULL OR end_date >= start_date`
- index (medication_id)
- index (prescription_id)

### medications

Medicine catalogue.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| name | VARCHAR(200) | no |  |
| generic_name | VARCHAR(200) | yes |  |
| strength | VARCHAR(60) | no |  |
| form | VARCHAR(60) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Rules and indexes:
- index (generic_name)
- unique (name, strength, form)

## Reminders

### medication_schedules

When a patient takes a medicine, with refill tracking.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| prescription_item_id | CHAR(36) | yes |  |
| medication_name | VARCHAR(200) | no |  |
| dose | VARCHAR(100) | no |  |
| times_of_day | JSON | no |  |
| start_date | DATE | no |  |
| end_date | DATE | yes |  |
| quantity_remaining | NUMERIC(10, 2) | yes |  |
| refill_threshold | NUMERIC(10, 2) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (prescription_item_id) → prescription_items(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `end_date IS NULL OR end_date >= start_date`
- index (patient_id)
- index (prescription_item_id)
- unique (id, patient_id)

### reminders

Any recurring or one-off health reminder.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| reminder_type | ENUM('medicine', 'water', 'walking', 'exercise', 'running', 'sleep', 'appointment', 'refill') | no |  |
| title | VARCHAR(200) | no |  |
| medication_schedule_id | CHAR(36) | yes |  |
| appointment_id | CHAR(36) | yes |  |
| frequency | ENUM('once', 'daily', 'weekly', 'monthly', 'interval') | no |  |
| interval_minutes | INTEGER | yes |  |
| days_of_week | JSON | yes |  |
| time_of_day | TIME | yes |  |
| timezone | VARCHAR(64) | no |  |
| next_run_at | DATETIME(6) | yes |  |
| voice_enabled | BOOL | no |  |
| voice_language | VARCHAR(10) | yes |  |
| is_active | BOOL | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |
| deleted_at | DATETIME(6) | yes |  |

Foreign keys:
- (appointment_id, patient_id) → appointments(id, patient_id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (medication_schedule_id, patient_id) → medication_schedules(id, patient_id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `frequency <> 'interval' OR interval_minutes > 0`
- index (is_active, next_run_at)
- index (patient_id)

### reminder_delivery_logs

Each delivery and the patient's response.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| reminder_id | CHAR(36) | no |  |
| scheduled_for | DATETIME(6) | no |  |
| channel | ENUM('email', 'push', 'voice') | no |  |
| status | ENUM('pending', 'sent', 'delivered', 'failed') | no |  |
| sent_at | DATETIME(6) | yes |  |
| user_response | ENUM('completed', 'skipped', 'snoozed') | yes |  |
| responded_at | DATETIME(6) | yes |  |
| failure_reason | VARCHAR(500) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (reminder_id) → reminders(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- unique (reminder_id, scheduled_for, channel)

## Consent and access

### patient_consents

Patient permission for a doctor, with scope, expiry and revocation.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| doctor_id | CHAR(36) | no |  |
| status | ENUM('requested', 'active', 'denied', 'revoked', 'expired') | no |  |
| purpose | VARCHAR(500) | no |  |
| can_view_history | BOOL | no |  |
| can_view_all_reports | BOOL | no |  |
| can_view_prescriptions | BOOL | no |  |
| granted_at | DATETIME(6) | yes |  |
| expires_at | DATETIME(6) | yes |  |
| revoked_at | DATETIME(6) | yes |  |
| active_flag | SMALLINT | yes | generated |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (doctor_id) → doctor_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `expires_at IS NULL OR granted_at IS NULL OR expires_at > granted_at`
- check `status <> 'active' OR (granted_at IS NOT NULL AND expires_at IS NOT NULL)`
- check `status <> 'revoked' OR revoked_at IS NOT NULL`
- index (doctor_id, status, expires_at)
- unique (id, patient_id)
- unique (patient_id, doctor_id, active_flag)

### report_access_grants

Single reports shared under a consent.

| Column | Type | Null | Notes |
|---|---|---|---|
| consent_id | CHAR(36) | no | PK |
| report_id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (consent_id, patient_id) → patient_consents(id, patient_id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (report_id, patient_id) → medical_reports(id, patient_id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (report_id, patient_id)

### report_access_logs

Every authorisation decision on patient data, allowed or denied.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT | no | PK |
| patient_id | CHAR(36) | no |  |
| report_id | CHAR(36) | yes |  |
| actor_user_id | CHAR(36) | no |  |
| consent_id | CHAR(36) | yes |  |
| resource | ENUM('history', 'report', 'prescriptions') | no |  |
| action | ENUM('view', 'download', 'analyze') | no |  |
| allowed | BOOL | no |  |
| ip_address | VARCHAR(45) | yes |  |
| occurred_at | DATETIME(6) | no |  |

Foreign keys:
- (actor_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (consent_id) → patient_consents(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT
- (report_id, patient_id) → medical_reports(id, patient_id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (actor_user_id, occurred_at)
- index (consent_id)
- index (patient_id, occurred_at)
- index (report_id, patient_id)

## Notifications, reporting, administration

### user_devices

Encrypted push tokens (needed to send push notifications).

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| platform | ENUM('android', 'ios', 'web') | no |  |
| push_token | MEDIUMBLOB | no | encrypted |
| revoked_at | DATETIME(6) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (user_id)

### notification_preferences

Opt in/out per channel and category.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| channel | ENUM('email', 'push', 'voice') | no |  |
| category | ENUM('reminder', 'appointment', 'consent', 'report', 'security', 'system') | no |  |
| is_enabled | BOOL | no |  |
| quiet_start | TIME | yes |  |
| quiet_end | TIME | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- unique (user_id, channel, category)

### notifications

Notification history and delivery status.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| user_id | CHAR(36) | no |  |
| channel | ENUM('email', 'push', 'voice') | no |  |
| category | ENUM('reminder', 'appointment', 'consent', 'report', 'security', 'system') | no |  |
| title | VARCHAR(200) | no |  |
| body | VARCHAR(1000) | no |  |
| status | ENUM('queued', 'sent', 'delivered', 'failed', 'cancelled') | no |  |
| attempt_count | INTEGER | no |  |
| scheduled_at | DATETIME(6) | yes |  |
| sent_at | DATETIME(6) | yes |  |
| delivered_at | DATETIME(6) | yes |  |
| read_at | DATETIME(6) | yes |  |
| failure_reason | VARCHAR(500) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (user_id) → users(id), ON DELETE CASCADE, ON UPDATE RESTRICT

Rules and indexes:
- index (status, scheduled_at)
- index (user_id, created_at)

### monthly_health_reports

Stored monthly summary and PDF reference.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | CHAR(36) | no | PK |
| patient_id | CHAR(36) | no |  |
| report_month | DATE | no |  |
| summary | MEDIUMBLOB | yes | encrypted |
| report_statistics | JSON | yes |  |
| prescription_summary | JSON | yes |  |
| appointment_summary | JSON | yes |  |
| reminder_statistics | JSON | yes |  |
| pdf_storage_key | VARCHAR(512) | yes |  |
| generated_at | DATETIME(6) | no |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (patient_id) → patient_profiles(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- check `DAYOFMONTH(report_month) = 1`
- unique (patient_id, report_month)

### audit_logs

Who changed what.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT | no | PK |
| actor_user_id | CHAR(36) | yes |  |
| action | VARCHAR(100) | no |  |
| entity_type | VARCHAR(60) | no |  |
| entity_id | VARCHAR(36) | yes |  |
| details | JSON | yes |  |
| occurred_at | DATETIME(6) | no |  |
| ip_address | VARCHAR(45) | yes |  |

Foreign keys:
- (actor_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (actor_user_id)
- index (entity_type, entity_id)
- index (occurred_at)

### security_events

Failed logins, token reuse and similar.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT | no | PK |
| user_id | CHAR(36) | yes |  |
| event_type | VARCHAR(60) | no |  |
| severity | ENUM('info', 'warning', 'critical') | no |  |
| details | JSON | yes |  |
| occurred_at | DATETIME(6) | no |  |
| ip_address | VARCHAR(45) | yes |  |

Foreign keys:
- (user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (event_type)
- index (occurred_at)
- index (user_id)

### system_settings

Configuration values. No secrets.

| Column | Type | Null | Notes |
|---|---|---|---|
| setting_key | VARCHAR(100) | no | PK |
| value | JSON | no |  |
| description | VARCHAR(255) | yes |  |
| updated_by_user_id | CHAR(36) | yes |  |
| created_at | DATETIME(6) | no |  |
| updated_at | DATETIME(6) | no |  |

Foreign keys:
- (updated_by_user_id) → users(id), ON DELETE RESTRICT, ON UPDATE RESTRICT

Rules and indexes:
- index (updated_by_user_id)
