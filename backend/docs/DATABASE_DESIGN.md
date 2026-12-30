# MediVault AI: database design

MySQL 8.0.16+ (CHECK constraints are enforced from that version), InnoDB, utf8mb4.
42 tables, 3 views. Per-table detail: `TABLE_DOCUMENTATION.md`. Diagram: `ER_DIAGRAM.md`.

## Main decisions
| Topic | Choice |
|---|---|
| Keys | UUID stored as CHAR(36) ascii. Append-only logs use BIGINT auto-increment. |
| Time | DATETIME(6) in UTC; every connection sets `time_zone='+00:00'`. Reminder and availability clock times carry an IANA time zone. |
| Names | `midiviai_db` is kept exactly as it already exists. |
| Medical ID | `MV-` plus 10 random characters; not guessable from other IDs. Knowing it grants no access. |
| Roles | One role per user (`users.role_id`). |
| Duplication | Email and phone live only in `users`. Two deliberate copies: `doctor_profiles.verification_status` (current state) and `prescription_items.medicine_name` (what was actually written). |
| Soft delete | `deleted_at` on accounts, profiles and clinical records. Tokens and preferences are hard deleted. Soft-deleted emails stay reserved. Queries must filter `deleted_at IS NULL`. |

## Relationships
- **One-to-one:** users–patient_profiles, users–doctor_profiles, appointments–consultations, appointment–its rescheduled replacement.
- **One-to-many:** patient to history, reports, appointments, prescriptions, reminders; report to analyses; analysis to parameters; prescription to items; reminder to delivery logs.
- **Many-to-many:** roles–permissions (`role_permissions`), patients–allergies (`patient_allergies`), patients–doctors (`patient_consents`, `appointments`), consents–reports (`report_access_grants`).

## Referential integrity
- ON DELETE RESTRICT protects clinical, consent and audit data.
- ON DELETE CASCADE only for owned children: tokens, devices, preferences, notifications, role links, availability, AI analyses and parameters, prescription items, reminder logs.
- ON UPDATE RESTRICT everywhere, because identifiers never change.
- Composite foreign keys stop cross-patient mix-ups: a shared report, a consultation, a prescription and a reminder must belong to the same patient as what they link to.
- Generated columns allow only one active consent per patient and doctor, and one live appointment per doctor and start time.

## Security
- Passwords: Argon2id. Tokens: only SHA-256 digests are stored.
- AES-256-GCM encryption for address, emergency phone, clinical notes, OCR text, AI summaries and push tokens (marked "encrypted" in the table documentation). The key is in `.env`, not in the database.
- **Not encrypted:** names, phone, email, condition and medicine names, report titles, allergy reactions, extracted lab values, dosages. They need to be searched or joined. Use disk encryption and TLS for MySQL.
- Reports: only bucket and key are stored; values containing `://` are rejected. The bucket must be private and the API should issue short-lived download links.
- Doctor access: `app/services/access.py` requires an active, unexpired consent and a verified, active doctor, and logs allowed and denied attempts. **The database cannot enforce this by itself: every API route that returns patient data must call it.**
- Admins get no automatic access to medical content.
- `sql/grants.sql` makes log tables insert-and-read only for the application account.
- AI output starts as `pending` review; any other review state requires a doctor and a time.

## Retention and deletion (proposal: confirm against the law that applies to you)
- Clinical records, consents and access logs: soft delete or revoke, retain for the legally required period.
- Expired tokens: purge after 30 days. Notifications: purge after 12 months.
- Account erasure: deactivate, then anonymise identifying fields once retention ends.
- No automatic purge job exists yet.

## Backup and recovery
- Daily: `mysqldump --single-transaction --routines --triggers -u <user> -p midiviai_db > backup.sql`, then encrypt the file.
- Keep binary logging on for point-in-time recovery.
- Back up `FIELD_ENCRYPTION_KEY` separately from the database. Without it encrypted columns are lost.
- Object storage needs its own backup. Test a restore into an empty database regularly.

## Still to be built
Authentication and CRUD APIs (the tables, hashing and token helpers are ready), authorisation for patient and admin routes, JWT issuing, file storage, OCR and AI pipeline, reminder scheduler, overlap checking for appointments of different lengths, marking old consents `expired` before a new one is granted, encryption key rotation.
