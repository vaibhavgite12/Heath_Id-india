-- MediVault AI initialisation script (MySQL 8.0.16+). Generated from the Alembic migrations.
-- Use EITHER this script OR "alembic upgrade head", not both. For an empty database only.
-- Run without --force so it stops at the first error (for example, an existing table).
CREATE DATABASE IF NOT EXISTS midiviai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE midiviai_db;
SET NAMES utf8mb4;
SET time_zone = '+00:00';
CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE allergies (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    category ENUM('drug','food','environmental','other') NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_allergies PRIMARY KEY (id), 
    CONSTRAINT uq_allergies_name UNIQUE (name)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE medical_conditions (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(200) NOT NULL, 
    icd10_code VARCHAR(10), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_medical_conditions PRIMARY KEY (id), 
    CONSTRAINT uq_medical_conditions_name UNIQUE (name)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_medical_conditions_icd10_code ON medical_conditions (icd10_code);

CREATE TABLE medications (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(200) NOT NULL, 
    generic_name VARCHAR(200), 
    strength VARCHAR(60) NOT NULL DEFAULT '', 
    form VARCHAR(60) NOT NULL DEFAULT '', 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_medications PRIMARY KEY (id), 
    CONSTRAINT uq_medications_name_strength_form UNIQUE (name, strength, form)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_medications_generic_name ON medications (generic_name);

CREATE TABLE permissions (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    code VARCHAR(100) NOT NULL, 
    description VARCHAR(255), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_permissions PRIMARY KEY (id), 
    CONSTRAINT uq_permissions_code UNIQUE (code)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE report_categories (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    description VARCHAR(255), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_report_categories PRIMARY KEY (id), 
    CONSTRAINT uq_report_categories_name UNIQUE (name)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE roles (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(50) NOT NULL, 
    description VARCHAR(255), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_roles PRIMARY KEY (id), 
    CONSTRAINT uq_roles_name UNIQUE (name)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE role_permissions (
    role_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    permission_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    CONSTRAINT pk_role_permissions PRIMARY KEY (role_id, permission_id), 
    CONSTRAINT fk_role_permissions_permission_id FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT fk_role_permissions_role_id FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);

CREATE TABLE users (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    role_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    phone VARCHAR(20), 
    password_hash VARCHAR(255) NOT NULL, 
    status ENUM('pending','active','deactivated','locked') NOT NULL DEFAULT 'pending', 
    email_verified_at DATETIME(6), 
    last_login_at DATETIME(6), 
    failed_login_count INTEGER NOT NULL DEFAULT 0, 
    locked_until DATETIME(6), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT fk_users_role_id FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_users_email UNIQUE (email)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_users_phone ON users (phone);

CREATE INDEX ix_users_role_id ON users (role_id);

CREATE TABLE audit_logs (
    id BIGINT NOT NULL AUTO_INCREMENT, 
    actor_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    action VARCHAR(100) NOT NULL, 
    entity_type VARCHAR(60) NOT NULL, 
    entity_id VARCHAR(36), 
    details JSON, 
    occurred_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    ip_address VARCHAR(45), 
    CONSTRAINT pk_audit_logs PRIMARY KEY (id), 
    CONSTRAINT fk_audit_logs_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_audit_logs_actor_user_id ON audit_logs (actor_user_id);

CREATE INDEX ix_audit_logs_entity_type_entity_id ON audit_logs (entity_type, entity_id);

CREATE INDEX ix_audit_logs_occurred_at ON audit_logs (occurred_at);

CREATE TABLE doctor_profiles (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    specialization VARCHAR(100) NOT NULL, 
    qualifications JSON NOT NULL, 
    experience_years SMALLINT NOT NULL DEFAULT 0, 
    medical_council VARCHAR(150) NOT NULL, 
    registration_number VARCHAR(60) NOT NULL, 
    hospital_name VARCHAR(200), 
    hospital_address VARCHAR(500), 
    verification_status ENUM('pending','verified','rejected','suspended') NOT NULL DEFAULT 'pending', 
    is_accepting_patients BOOL NOT NULL DEFAULT 1, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_doctor_profiles PRIMARY KEY (id), 
    CONSTRAINT ck_doctor_profiles_experience CHECK (experience_years BETWEEN 0 AND 80), 
    CONSTRAINT fk_doctor_profiles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_doctor_profiles_medical_council_registration_number UNIQUE (medical_council, registration_number), 
    CONSTRAINT uq_doctor_profiles_user_id UNIQUE (user_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_doctor_profiles_specialization ON doctor_profiles (specialization);

CREATE INDEX ix_doctor_profiles_verification_status ON doctor_profiles (verification_status);

CREATE TABLE email_verification_tokens (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    used_at DATETIME(6), 
    token_hash BINARY(32) NOT NULL, 
    expires_at DATETIME(6) NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_email_verification_tokens PRIMARY KEY (id), 
    CONSTRAINT fk_email_verification_tokens_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_email_verification_tokens_token_hash UNIQUE (token_hash)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_email_verification_tokens_expires_at ON email_verification_tokens (expires_at);

CREATE INDEX ix_email_verification_tokens_user_id ON email_verification_tokens (user_id);

CREATE TABLE notification_preferences (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    channel ENUM('email','push','voice') NOT NULL, 
    category ENUM('reminder','appointment','consent','report','security','system') NOT NULL, 
    is_enabled BOOL NOT NULL DEFAULT 1, 
    quiet_start TIME, 
    quiet_end TIME, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_notification_preferences PRIMARY KEY (id), 
    CONSTRAINT fk_notification_preferences_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_notification_preferences_user_id_channel_category UNIQUE (user_id, channel, category)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE notifications (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    channel ENUM('email','push','voice') NOT NULL, 
    category ENUM('reminder','appointment','consent','report','security','system') NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    body VARCHAR(1000) NOT NULL, 
    status ENUM('queued','sent','delivered','failed','cancelled') NOT NULL DEFAULT 'queued', 
    attempt_count INTEGER NOT NULL DEFAULT 0, 
    scheduled_at DATETIME(6), 
    sent_at DATETIME(6), 
    delivered_at DATETIME(6), 
    read_at DATETIME(6), 
    failure_reason VARCHAR(500), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_notifications PRIMARY KEY (id), 
    CONSTRAINT fk_notifications_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_notifications_status_scheduled_at ON notifications (status, scheduled_at);

CREATE INDEX ix_notifications_user_id_created_at ON notifications (user_id, created_at);

CREATE TABLE password_reset_tokens (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    used_at DATETIME(6), 
    token_hash BINARY(32) NOT NULL, 
    expires_at DATETIME(6) NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_password_reset_tokens PRIMARY KEY (id), 
    CONSTRAINT fk_password_reset_tokens_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_password_reset_tokens_token_hash UNIQUE (token_hash)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_password_reset_tokens_expires_at ON password_reset_tokens (expires_at);

CREATE INDEX ix_password_reset_tokens_user_id ON password_reset_tokens (user_id);

CREATE TABLE patient_profiles (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    medical_id VARCHAR(20) NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    date_of_birth DATE NOT NULL, 
    gender ENUM('female','male','other','undisclosed') NOT NULL, 
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-','unknown') NOT NULL DEFAULT 'unknown', 
    address MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_patient_profiles PRIMARY KEY (id), 
    CONSTRAINT fk_patient_profiles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_patient_profiles_medical_id UNIQUE (medical_id), 
    CONSTRAINT uq_patient_profiles_user_id UNIQUE (user_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_patient_profiles_full_name ON patient_profiles (full_name);

CREATE TABLE refresh_tokens (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    family_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    revoked_at DATETIME(6), 
    user_agent VARCHAR(255), 
    ip_address VARCHAR(45), 
    token_hash BINARY(32) NOT NULL, 
    expires_at DATETIME(6) NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_refresh_tokens PRIMARY KEY (id), 
    CONSTRAINT fk_refresh_tokens_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_refresh_tokens_expires_at ON refresh_tokens (expires_at);

CREATE INDEX ix_refresh_tokens_family_id ON refresh_tokens (family_id);

CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);

CREATE TABLE security_events (
    id BIGINT NOT NULL AUTO_INCREMENT, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    event_type VARCHAR(60) NOT NULL, 
    severity ENUM('info','warning','critical') NOT NULL, 
    details JSON, 
    occurred_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    ip_address VARCHAR(45), 
    CONSTRAINT pk_security_events PRIMARY KEY (id), 
    CONSTRAINT fk_security_events_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_security_events_event_type ON security_events (event_type);

CREATE INDEX ix_security_events_occurred_at ON security_events (occurred_at);

CREATE INDEX ix_security_events_user_id ON security_events (user_id);

CREATE TABLE system_settings (
    setting_key VARCHAR(100) NOT NULL, 
    value JSON NOT NULL, 
    description VARCHAR(255), 
    updated_by_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_system_settings PRIMARY KEY (setting_key), 
    CONSTRAINT fk_system_settings_updated_by_user_id FOREIGN KEY(updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_system_settings_updated_by_user_id ON system_settings (updated_by_user_id);

CREATE TABLE user_devices (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    platform ENUM('android','ios','web') NOT NULL, 
    push_token MEDIUMBLOB NOT NULL, 
    revoked_at DATETIME(6), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_user_devices PRIMARY KEY (id), 
    CONSTRAINT fk_user_devices_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_user_devices_user_id ON user_devices (user_id);

CREATE TABLE appointments (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    starts_at DATETIME(6) NOT NULL, 
    ends_at DATETIME(6) NOT NULL, 
    status ENUM('requested','confirmed','completed','cancelled','rescheduled','no_show') NOT NULL DEFAULT 'requested', 
    reason VARCHAR(500), 
    rescheduled_from_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    cancelled_at DATETIME(6), 
    cancelled_by_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    cancellation_reason VARCHAR(500), 
    booked_slot DATETIME(6) GENERATED ALWAYS AS (IF(status IN ('requested','confirmed'), starts_at, NULL)) VIRTUAL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_appointments PRIMARY KEY (id), 
    CONSTRAINT ck_appointments_time_order CHECK (ends_at > starts_at), 
    CONSTRAINT fk_appointments_cancelled_by_user_id FOREIGN KEY(cancelled_by_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_appointments_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_appointments_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_appointments_rescheduled_from_id FOREIGN KEY(rescheduled_from_id) REFERENCES appointments (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_appointments_doctor_id_booked_slot UNIQUE (doctor_id, booked_slot), 
    CONSTRAINT uq_appointments_id_patient_id_doctor_id UNIQUE (id, patient_id, doctor_id), 
    CONSTRAINT uq_appointments_id_patient_id UNIQUE (id, patient_id), 
    CONSTRAINT uq_appointments_rescheduled_from_id UNIQUE (rescheduled_from_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_appointments_cancelled_by_user_id ON appointments (cancelled_by_user_id);

CREATE INDEX ix_appointments_doctor_id_starts_at ON appointments (doctor_id, starts_at);

CREATE INDEX ix_appointments_patient_id_starts_at ON appointments (patient_id, starts_at);

CREATE TABLE doctor_availability (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    day_of_week SMALLINT NOT NULL, 
    start_time TIME NOT NULL, 
    end_time TIME NOT NULL, 
    timezone VARCHAR(64) NOT NULL, 
    slot_minutes SMALLINT NOT NULL DEFAULT 15, 
    is_active BOOL NOT NULL DEFAULT 1, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_doctor_availability PRIMARY KEY (id), 
    CONSTRAINT ck_doctor_availability_day CHECK (day_of_week BETWEEN 0 AND 6), 
    CONSTRAINT ck_doctor_availability_time_order CHECK (end_time > start_time), 
    CONSTRAINT ck_doctor_availability_slot CHECK (slot_minutes BETWEEN 5 AND 240), 
    CONSTRAINT fk_doctor_availability_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_doctor_availability_doctor_id_day_of_week_start_time UNIQUE (doctor_id, day_of_week, start_time)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE doctor_verifications (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    reviewed_by_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    status ENUM('submitted','approved','rejected','revoked') NOT NULL DEFAULT 'submitted', 
    document_storage_key VARCHAR(512), 
    remarks VARCHAR(1000), 
    reviewed_at DATETIME(6), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_doctor_verifications PRIMARY KEY (id), 
    CONSTRAINT fk_doctor_verifications_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_doctor_verifications_reviewed_by_user_id FOREIGN KEY(reviewed_by_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_doctor_verifications_doctor_id ON doctor_verifications (doctor_id);

CREATE INDEX ix_doctor_verifications_reviewed_by_user_id ON doctor_verifications (reviewed_by_user_id);

CREATE TABLE emergency_contacts (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    relationship_to_patient VARCHAR(50) NOT NULL, 
    phone MEDIUMBLOB NOT NULL, 
    priority SMALLINT NOT NULL DEFAULT 1, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_emergency_contacts PRIMARY KEY (id), 
    CONSTRAINT fk_emergency_contacts_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_emergency_contacts_patient_id ON emergency_contacts (patient_id);

CREATE TABLE family_medical_history (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    condition_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    relation VARCHAR(50) NOT NULL, 
    age_at_onset SMALLINT, 
    notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_family_medical_history PRIMARY KEY (id), 
    CONSTRAINT fk_family_medical_history_condition_id FOREIGN KEY(condition_id) REFERENCES medical_conditions (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_family_medical_history_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_family_medical_history_condition_id ON family_medical_history (condition_id);

CREATE INDEX ix_family_medical_history_patient_id ON family_medical_history (patient_id);

CREATE TABLE hospitalizations (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    hospital_name VARCHAR(200) NOT NULL, 
    reason VARCHAR(500) NOT NULL, 
    admitted_on DATE NOT NULL, 
    discharged_on DATE, 
    notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_hospitalizations PRIMARY KEY (id), 
    CONSTRAINT ck_hospitalizations_dates CHECK (discharged_on IS NULL OR discharged_on >= admitted_on), 
    CONSTRAINT fk_hospitalizations_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_hospitalizations_patient_id ON hospitalizations (patient_id);

CREATE TABLE medical_history (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    condition_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    recorded_by_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    entry_type ENUM('disease','chronic_condition','medical_note') NOT NULL, 
    status ENUM('active','resolved','unknown') NOT NULL DEFAULT 'unknown', 
    onset_on DATE, 
    resolved_on DATE, 
    notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_medical_history PRIMARY KEY (id), 
    CONSTRAINT ck_medical_history_dates CHECK (resolved_on IS NULL OR onset_on IS NULL OR resolved_on >= onset_on), 
    CONSTRAINT fk_medical_history_condition_id FOREIGN KEY(condition_id) REFERENCES medical_conditions (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_medical_history_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_medical_history_recorded_by_user_id FOREIGN KEY(recorded_by_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_medical_history_condition_id ON medical_history (condition_id);

CREATE INDEX ix_medical_history_patient_id_entry_type_status ON medical_history (patient_id, entry_type, status);

CREATE INDEX ix_medical_history_recorded_by_user_id ON medical_history (recorded_by_user_id);

CREATE TABLE medical_reports (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    category_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    uploaded_by_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    report_date DATE, 
    uploaded_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    storage_bucket VARCHAR(100) NOT NULL, 
    storage_key VARCHAR(512) NOT NULL, 
    original_filename VARCHAR(255) NOT NULL, 
    mime_type VARCHAR(50) NOT NULL, 
    file_size_bytes BIGINT NOT NULL, 
    sha256 BINARY(32) NOT NULL, 
    file_metadata JSON, 
    status ENUM('uploaded','processing','available','rejected','archived') NOT NULL DEFAULT 'uploaded', 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_medical_reports PRIMARY KEY (id), 
    CONSTRAINT ck_medical_reports_mime CHECK (mime_type IN ('application/pdf','image/jpeg','image/png')), 
    CONSTRAINT ck_medical_reports_no_url CHECK (LOCATE('://', storage_key) = 0), 
    CONSTRAINT ck_medical_reports_size CHECK (file_size_bytes > 0), 
    CONSTRAINT fk_medical_reports_category_id FOREIGN KEY(category_id) REFERENCES report_categories (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_medical_reports_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_medical_reports_uploaded_by_user_id FOREIGN KEY(uploaded_by_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_medical_reports_id_patient_id UNIQUE (id, patient_id), 
    CONSTRAINT uq_medical_reports_storage_bucket_storage_key UNIQUE (storage_bucket, storage_key)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_medical_reports_category_id ON medical_reports (category_id);

CREATE INDEX ix_medical_reports_patient_id_report_date ON medical_reports (patient_id, report_date);

CREATE INDEX ix_medical_reports_sha256 ON medical_reports (sha256);

CREATE INDEX ix_medical_reports_uploaded_by_user_id ON medical_reports (uploaded_by_user_id);

CREATE TABLE monthly_health_reports (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    report_month DATE NOT NULL, 
    summary MEDIUMBLOB, 
    report_statistics JSON, 
    prescription_summary JSON, 
    appointment_summary JSON, 
    reminder_statistics JSON, 
    pdf_storage_key VARCHAR(512), 
    generated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_monthly_health_reports PRIMARY KEY (id), 
    CONSTRAINT ck_monthly_health_reports_first_day CHECK (DAYOFMONTH(report_month) = 1), 
    CONSTRAINT fk_monthly_health_reports_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_monthly_health_reports_patient_id_report_month UNIQUE (patient_id, report_month)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE patient_allergies (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    allergy_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    severity ENUM('mild','moderate','severe','unknown') NOT NULL DEFAULT 'unknown', 
    reaction VARCHAR(500), 
    noted_on DATE, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_patient_allergies PRIMARY KEY (id), 
    CONSTRAINT fk_patient_allergies_allergy_id FOREIGN KEY(allergy_id) REFERENCES allergies (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_patient_allergies_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_patient_allergies_patient_id_allergy_id UNIQUE (patient_id, allergy_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_patient_allergies_allergy_id ON patient_allergies (allergy_id);

CREATE TABLE patient_consents (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    status ENUM('requested','active','denied','revoked','expired') NOT NULL DEFAULT 'requested', 
    purpose VARCHAR(500) NOT NULL, 
    can_view_history BOOL NOT NULL DEFAULT 0, 
    can_view_all_reports BOOL NOT NULL DEFAULT 0, 
    can_view_prescriptions BOOL NOT NULL DEFAULT 0, 
    granted_at DATETIME(6), 
    expires_at DATETIME(6), 
    revoked_at DATETIME(6), 
    active_flag SMALLINT GENERATED ALWAYS AS (IF(status = 'active', 1, NULL)) VIRTUAL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_patient_consents PRIMARY KEY (id), 
    CONSTRAINT ck_patient_consents_active CHECK (status <> 'active' OR (granted_at IS NOT NULL AND expires_at IS NOT NULL)), 
    CONSTRAINT ck_patient_consents_revoked CHECK (status <> 'revoked' OR revoked_at IS NOT NULL), 
    CONSTRAINT ck_patient_consents_expiry CHECK (expires_at IS NULL OR granted_at IS NULL OR expires_at > granted_at), 
    CONSTRAINT fk_patient_consents_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_patient_consents_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_patient_consents_id_patient_id UNIQUE (id, patient_id), 
    CONSTRAINT uq_patient_consents_patient_id_doctor_id_active_flag UNIQUE (patient_id, doctor_id, active_flag)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_patient_consents_doctor_id_status_expires_at ON patient_consents (doctor_id, status, expires_at);

CREATE TABLE surgeries (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    procedure_name VARCHAR(200) NOT NULL, 
    performed_on DATE, 
    hospital_name VARCHAR(200), 
    surgeon_name VARCHAR(150), 
    notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_surgeries PRIMARY KEY (id), 
    CONSTRAINT fk_surgeries_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_surgeries_patient_id ON surgeries (patient_id);

CREATE TABLE vaccinations (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    vaccine_name VARCHAR(150) NOT NULL, 
    dose_number SMALLINT, 
    administered_on DATE NOT NULL, 
    next_due_on DATE, 
    provider VARCHAR(200), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_vaccinations PRIMARY KEY (id), 
    CONSTRAINT fk_vaccinations_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_vaccinations_next_due_on ON vaccinations (next_due_on);

CREATE INDEX ix_vaccinations_patient_id ON vaccinations (patient_id);

CREATE TABLE ai_analyses (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    report_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    status ENUM('queued','processing','completed','failed') NOT NULL DEFAULT 'queued', 
    ocr_text MEDIUMBLOB, 
    summary MEDIUMBLOB, 
    explanation MEDIUMBLOB, 
    model_name VARCHAR(100) NOT NULL, 
    model_version VARCHAR(50) NOT NULL, 
    started_at DATETIME(6), 
    completed_at DATETIME(6), 
    error_message VARCHAR(1000), 
    review_status ENUM('pending','approved','corrected','rejected') NOT NULL DEFAULT 'pending', 
    reviewed_by_doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    reviewed_at DATETIME(6), 
    review_notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_ai_analyses PRIMARY KEY (id), 
    CONSTRAINT ck_ai_analyses_reviewer_required CHECK (review_status = 'pending' OR (reviewed_by_doctor_id IS NOT NULL AND reviewed_at IS NOT NULL)), 
    CONSTRAINT fk_ai_analyses_report_id FOREIGN KEY(report_id) REFERENCES medical_reports (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT fk_ai_analyses_reviewed_by_doctor_id FOREIGN KEY(reviewed_by_doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_ai_analyses_report_id ON ai_analyses (report_id);

CREATE INDEX ix_ai_analyses_reviewed_by_doctor_id ON ai_analyses (reviewed_by_doctor_id);

CREATE INDEX ix_ai_analyses_status_created_at ON ai_analyses (status, created_at);

CREATE TABLE consultations (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    appointment_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    consulted_at DATETIME(6) NOT NULL, 
    chief_complaint MEDIUMBLOB, 
    clinical_notes MEDIUMBLOB, 
    follow_up_on DATE, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_consultations PRIMARY KEY (id), 
    CONSTRAINT fk_consultations_appointment FOREIGN KEY(appointment_id, patient_id, doctor_id) REFERENCES appointments (id, patient_id, doctor_id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_consultations_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_consultations_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_consultations_appointment_id UNIQUE (appointment_id), 
    CONSTRAINT uq_consultations_id_patient_id_doctor_id UNIQUE (id, patient_id, doctor_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_consultations_doctor_id ON consultations (doctor_id);

CREATE INDEX ix_consultations_patient_id_consulted_at ON consultations (patient_id, consulted_at);

CREATE TABLE report_access_grants (
    consent_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    report_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_report_access_grants PRIMARY KEY (consent_id, report_id), 
    CONSTRAINT fk_grants_consent FOREIGN KEY(consent_id, patient_id) REFERENCES patient_consents (id, patient_id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_grants_report FOREIGN KEY(report_id, patient_id) REFERENCES medical_reports (id, patient_id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_report_access_grants_report_id_patient_id ON report_access_grants (report_id, patient_id);

CREATE TABLE report_access_logs (
    id BIGINT NOT NULL AUTO_INCREMENT, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    report_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    actor_user_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    consent_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    resource ENUM('history','report','prescriptions') NOT NULL, 
    action ENUM('view','download','analyze') NOT NULL, 
    allowed BOOL NOT NULL, 
    ip_address VARCHAR(45), 
    occurred_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_report_access_logs PRIMARY KEY (id), 
    CONSTRAINT fk_report_access_logs_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_report_access_logs_consent_id FOREIGN KEY(consent_id) REFERENCES patient_consents (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_report_access_logs_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_access_logs_report FOREIGN KEY(report_id, patient_id) REFERENCES medical_reports (id, patient_id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_report_access_logs_actor_user_id_occurred_at ON report_access_logs (actor_user_id, occurred_at);

CREATE INDEX ix_report_access_logs_consent_id ON report_access_logs (consent_id);

CREATE INDEX ix_report_access_logs_patient_id_occurred_at ON report_access_logs (patient_id, occurred_at);

CREATE INDEX ix_report_access_logs_report_id_patient_id ON report_access_logs (report_id, patient_id);

CREATE TABLE ai_analysis_parameters (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    analysis_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    value_numeric NUMERIC(14, 4), 
    value_text VARCHAR(255), 
    unit VARCHAR(40), 
    reference_low NUMERIC(14, 4), 
    reference_high NUMERIC(14, 4), 
    reference_text VARCHAR(255), 
    abnormal_flag ENUM('normal','low','high','abnormal','unknown') NOT NULL DEFAULT 'unknown', 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_ai_analysis_parameters PRIMARY KEY (id), 
    CONSTRAINT ck_ai_analysis_parameters_range CHECK (reference_low IS NULL OR reference_high IS NULL OR reference_low <= reference_high), 
    CONSTRAINT fk_ai_analysis_parameters_analysis_id FOREIGN KEY(analysis_id) REFERENCES ai_analyses (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_ai_analysis_parameters_analysis_id_name UNIQUE (analysis_id, name)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE prescriptions (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    doctor_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    consultation_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    issued_at DATETIME(6) NOT NULL, 
    status ENUM('draft','active','completed','cancelled') NOT NULL DEFAULT 'draft', 
    notes MEDIUMBLOB, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_prescriptions PRIMARY KEY (id), 
    CONSTRAINT fk_prescriptions_consultation FOREIGN KEY(consultation_id, patient_id, doctor_id) REFERENCES consultations (id, patient_id, doctor_id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_prescriptions_doctor_id FOREIGN KEY(doctor_id) REFERENCES doctor_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_prescriptions_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_prescriptions_consultation_id ON prescriptions (consultation_id);

CREATE INDEX ix_prescriptions_doctor_id ON prescriptions (doctor_id);

CREATE INDEX ix_prescriptions_patient_id_status ON prescriptions (patient_id, status);

CREATE TABLE prescription_items (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    prescription_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    medication_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    medicine_name VARCHAR(200) NOT NULL, 
    dosage VARCHAR(100) NOT NULL, 
    frequency VARCHAR(100) NOT NULL, 
    duration_days SMALLINT, 
    instructions VARCHAR(1000), 
    start_date DATE NOT NULL, 
    end_date DATE, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_prescription_items PRIMARY KEY (id), 
    CONSTRAINT ck_prescription_items_duration CHECK (duration_days IS NULL OR duration_days > 0), 
    CONSTRAINT ck_prescription_items_dates CHECK (end_date IS NULL OR end_date >= start_date), 
    CONSTRAINT fk_prescription_items_medication_id FOREIGN KEY(medication_id) REFERENCES medications (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_prescription_items_prescription_id FOREIGN KEY(prescription_id) REFERENCES prescriptions (id) ON DELETE CASCADE ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_prescription_items_medication_id ON prescription_items (medication_id);

CREATE INDEX ix_prescription_items_prescription_id ON prescription_items (prescription_id);

CREATE TABLE medication_schedules (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    prescription_item_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    medication_name VARCHAR(200) NOT NULL, 
    dose VARCHAR(100) NOT NULL, 
    times_of_day JSON NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE, 
    quantity_remaining NUMERIC(10, 2), 
    refill_threshold NUMERIC(10, 2), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_medication_schedules PRIMARY KEY (id), 
    CONSTRAINT ck_medication_schedules_dates CHECK (end_date IS NULL OR end_date >= start_date), 
    CONSTRAINT fk_medication_schedules_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_medication_schedules_prescription_item_id FOREIGN KEY(prescription_item_id) REFERENCES prescription_items (id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT uq_medication_schedules_id_patient_id UNIQUE (id, patient_id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_medication_schedules_patient_id ON medication_schedules (patient_id);

CREATE INDEX ix_medication_schedules_prescription_item_id ON medication_schedules (prescription_item_id);

CREATE TABLE reminders (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    patient_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    reminder_type ENUM('medicine','water','walking','exercise','running','sleep','appointment','refill') NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    medication_schedule_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    appointment_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin, 
    frequency ENUM('once','daily','weekly','monthly','interval') NOT NULL, 
    interval_minutes INTEGER, 
    days_of_week JSON, 
    time_of_day TIME, 
    timezone VARCHAR(64) NOT NULL, 
    next_run_at DATETIME(6), 
    voice_enabled BOOL NOT NULL DEFAULT 0, 
    voice_language VARCHAR(10), 
    is_active BOOL NOT NULL DEFAULT 1, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    deleted_at DATETIME(6), 
    CONSTRAINT pk_reminders PRIMARY KEY (id), 
    CONSTRAINT ck_reminders_interval CHECK (frequency <> 'interval' OR interval_minutes > 0), 
    CONSTRAINT fk_reminders_appointment FOREIGN KEY(appointment_id, patient_id) REFERENCES appointments (id, patient_id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_reminders_schedule FOREIGN KEY(medication_schedule_id, patient_id) REFERENCES medication_schedules (id, patient_id) ON DELETE RESTRICT ON UPDATE RESTRICT, 
    CONSTRAINT fk_reminders_patient_id FOREIGN KEY(patient_id) REFERENCES patient_profiles (id) ON DELETE RESTRICT ON UPDATE RESTRICT
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_reminders_is_active_next_run_at ON reminders (is_active, next_run_at);

CREATE INDEX ix_reminders_patient_id ON reminders (patient_id);

CREATE TABLE reminder_delivery_logs (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    reminder_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, 
    scheduled_for DATETIME(6) NOT NULL, 
    channel ENUM('email','push','voice') NOT NULL, 
    status ENUM('pending','sent','delivered','failed') NOT NULL DEFAULT 'pending', 
    sent_at DATETIME(6), 
    user_response ENUM('completed','skipped','snoozed'), 
    responded_at DATETIME(6), 
    failure_reason VARCHAR(500), 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    CONSTRAINT pk_reminder_delivery_logs PRIMARY KEY (id), 
    CONSTRAINT fk_reminder_delivery_logs_reminder_id FOREIGN KEY(reminder_id) REFERENCES reminders (id) ON DELETE CASCADE ON UPDATE RESTRICT, 
    CONSTRAINT uq_reminder_delivery_logs_reminder_id_scheduled_for_channel UNIQUE (reminder_id, scheduled_for, channel)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_0900_ai_ci;

INSERT INTO alembic_version (version_num) VALUES ('0001');

-- Running upgrade 0001 -> 0002

INSERT INTO roles (id, name, description) VALUES ('851738be-d7f6-5da4-a8ac-e3c37f53145e', 'patient', 'Owns their medical record');

INSERT INTO roles (id, name, description) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', 'doctor', 'Clinician; needs verification and consent');

INSERT INTO roles (id, name, description) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', 'admin', 'Manages accounts; no automatic access to medical content');

INSERT INTO permissions (id, code) VALUES ('601af949-003a-5b86-a57d-e1c89fd41ae6', 'own_record:read');

INSERT INTO permissions (id, code) VALUES ('9a3a59d9-8d06-50ca-8a52-117ce0bb2253', 'own_record:write');

INSERT INTO permissions (id, code) VALUES ('7c428949-85cb-5503-b2ee-b0e4d145f56b', 'consent:manage');

INSERT INTO permissions (id, code) VALUES ('43c43b1b-6994-56d1-bb53-9c3f9057a8c2', 'appointment:book');

INSERT INTO permissions (id, code) VALUES ('56aa7f18-12e6-51fc-aaeb-f88013cde5d6', 'patient_record:read');

INSERT INTO permissions (id, code) VALUES ('780142f2-97f7-5f4d-ad03-01e6f85d6c35', 'consultation:write');

INSERT INTO permissions (id, code) VALUES ('b9e786b0-f476-50c5-be8d-f82a348df4c1', 'prescription:write');

INSERT INTO permissions (id, code) VALUES ('85c3a8e3-6776-593a-9f43-67ba8c62b0d2', 'ai_analysis:review');

INSERT INTO permissions (id, code) VALUES ('25ce8234-700c-5bfd-8e36-2841763f8b0d', 'availability:manage');

INSERT INTO permissions (id, code) VALUES ('3784add3-a9c7-57c5-a9e9-d28b4568afa3', 'user:manage');

INSERT INTO permissions (id, code) VALUES ('9141b222-3ea7-569d-8f7f-ac73731b4061', 'doctor:verify');

INSERT INTO permissions (id, code) VALUES ('0cb557ec-e2f7-5204-8232-e7a6ce35a6fa', 'role:manage');

INSERT INTO permissions (id, code) VALUES ('5128dce7-8267-581b-8639-97e4a8659d0d', 'audit:read');

INSERT INTO permissions (id, code) VALUES ('06fb586e-4e21-581e-88c2-5a8204ff6de2', 'settings:manage');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('851738be-d7f6-5da4-a8ac-e3c37f53145e', '601af949-003a-5b86-a57d-e1c89fd41ae6');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('851738be-d7f6-5da4-a8ac-e3c37f53145e', '9a3a59d9-8d06-50ca-8a52-117ce0bb2253');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('851738be-d7f6-5da4-a8ac-e3c37f53145e', '7c428949-85cb-5503-b2ee-b0e4d145f56b');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('851738be-d7f6-5da4-a8ac-e3c37f53145e', '43c43b1b-6994-56d1-bb53-9c3f9057a8c2');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', '56aa7f18-12e6-51fc-aaeb-f88013cde5d6');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', '780142f2-97f7-5f4d-ad03-01e6f85d6c35');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', 'b9e786b0-f476-50c5-be8d-f82a348df4c1');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', '85c3a8e3-6776-593a-9f43-67ba8c62b0d2');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('6aa7ed1d-b9a1-519c-b7df-a4588aeff306', '25ce8234-700c-5bfd-8e36-2841763f8b0d');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', '3784add3-a9c7-57c5-a9e9-d28b4568afa3');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', '9141b222-3ea7-569d-8f7f-ac73731b4061');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', '0cb557ec-e2f7-5204-8232-e7a6ce35a6fa');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', '5128dce7-8267-581b-8639-97e4a8659d0d');

INSERT INTO role_permissions (role_id, permission_id) VALUES ('11365da9-56f7-58a9-8ae4-05f505fcd0b9', '06fb586e-4e21-581e-88c2-5a8204ff6de2');

INSERT INTO report_categories (id, name) VALUES ('8b52abd4-9457-5dff-88af-10a0cdb7586b', 'Blood Test');

INSERT INTO report_categories (id, name) VALUES ('0e8f36eb-68fe-5211-8da1-b50977acab1a', 'Urine Test');

INSERT INTO report_categories (id, name) VALUES ('007deb2a-b0ec-5f25-9a9f-ef6638e2cf97', 'Radiology');

INSERT INTO report_categories (id, name) VALUES ('f37dc2db-ad02-5264-8ec9-457289d5c8f8', 'Cardiology');

INSERT INTO report_categories (id, name) VALUES ('873a279a-0d3b-5fcf-a305-fd3f15cb321d', 'Pathology');

INSERT INTO report_categories (id, name) VALUES ('6699bcbe-3a22-57d4-a7ca-0c339c3c58d1', 'Discharge Summary');

INSERT INTO report_categories (id, name) VALUES ('844792d9-ee83-5240-9b4d-67dfc1542a1f', 'Prescription Scan');

INSERT INTO report_categories (id, name) VALUES ('cc72a20d-8cd1-5047-a750-ad33fa68a750', 'Vaccination Record');

INSERT INTO report_categories (id, name) VALUES ('43866ce7-7b18-5547-8035-6a3dafc085b4', 'Other');

CREATE SQL SECURITY INVOKER VIEW v_active_consents AS SELECT c.id AS consent_id, c.patient_id, p.medical_id, c.doctor_id, c.can_view_history,
               c.can_view_all_reports, c.can_view_prescriptions, c.granted_at, c.expires_at
        FROM patient_consents c
        JOIN patient_profiles p ON p.id = c.patient_id AND p.deleted_at IS NULL
        JOIN doctor_profiles d ON d.id = c.doctor_id AND d.deleted_at IS NULL
        WHERE c.status = 'active' AND c.expires_at > UTC_TIMESTAMP(6) AND d.verification_status = 'verified';

CREATE SQL SECURITY INVOKER VIEW v_monthly_report_counts AS SELECT patient_id, DATE_SUB(DATE(uploaded_at), INTERVAL DAYOFMONTH(uploaded_at) - 1 DAY) AS month,
               category_id, COUNT(*) AS report_count
        FROM medical_reports WHERE deleted_at IS NULL
        GROUP BY patient_id, month, category_id;

CREATE SQL SECURITY INVOKER VIEW v_monthly_reminder_completion AS SELECT r.patient_id, DATE_SUB(DATE(l.scheduled_for), INTERVAL DAYOFMONTH(l.scheduled_for) - 1 DAY) AS month,
               r.reminder_type,
               COUNT(DISTINCT l.reminder_id, l.scheduled_for) AS due_count,
               COUNT(DISTINCT CASE WHEN l.user_response = 'completed'
                     THEN CONCAT(l.reminder_id, '|', l.scheduled_for) END) AS completed_count
        FROM reminder_delivery_logs l JOIN reminders r ON r.id = l.reminder_id
        GROUP BY r.patient_id, month, r.reminder_type;

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

