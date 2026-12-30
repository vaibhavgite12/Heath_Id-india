# MediVault AI – AI Medical History Management System

A full-stack healthcare platform where patients securely manage their medical history, reports, and reminders, and verified doctors access patient records strictly with active, scoped patient consent.

## Main Features
- **Authentication & RBAC**: Patient and doctor registration, Argon2id password hashing, HS256 JWT access tokens, SHA-256 refresh token rotation with reuse detection, login lockout, and audit/security logging.
- **Patient Portal**: Dashboard with quick actions, profile management (`MV-` Medical ID), medical history, allergies, surgeries, hospitalizations, vaccinations, emergency contacts, and scoped consent management.
- **Medical Reports**: Secure PDF/JPG/JPEG/PNG upload (extension, MIME, magic-byte, and size checks), private local storage, metadata view, attachment download with access logging, and soft deletion.
- **AI Medical Report Summary**: Configurable backend AI provider (Google Gemini default, optional OpenAI-compatible) generating informational English and Marathi summaries with normal/abnormal parameters, simple explanations, questions for the doctor, and a clear non-diagnostic disclaimer.
- **Reminder & Voice Notification System**: CRUD and completion tracking for 9 categories (Medicine, Drink Water, Walking, Running, Exercise, Sleeping, Doctor Appointment, Medical Test, Custom), browser Web Notifications, and Web Speech API voice announcements (active while the app tab is open).
- **Doctor Portal & Admin Verification**: Doctor registration/profile, admin approval/rejection workflow, consented patient search, and scoped read/download access backed by `report_access_logs`.

## Technology Stack
- **Backend**: Python 3.14, FastAPI, SQLAlchemy 2.0, PyMySQL, Pydantic v2, Alembic, Argon2id (`argon2-cffi`), PyJWT, `cryptography` (AES-256-GCM), `httpx`, `pypdf`, `Pillow`, Pytest.
- **Database**: MySQL 8.0 (43 base tables including `alembic_version`, 3 views, 61 foreign keys, 20 CHECK constraints, 144 indexes; Alembic revision `0004`).
- **Frontend**: React 19, Vite 8, JavaScript, React Router DOM, Axios, CSS, Web Notifications API, Web Speech API.

## Architecture Overview
```text
Browser (React + Vite)
   │  /api, /health (Vite proxy in dev; Nginx reverse proxy or CORS in prod)
   ▼
FastAPI Backend (app/main.py)
   ├── API Routers (app/api/v1/*)
   ├── Services (business logic, consent checks, AI provider, report processor)
   ├── Repositories (SQLAlchemy 2.0 queries)
   ├── MySQL 8.0 (encrypted sensitive columns via AES-256-GCM)
   └── Private Local Storage (uploads/reports/<patient_id>/<uuid>.<ext>)
```

## Project Folder Structure
```text
medivault_backend/
├── README.md
├── .gitignore
├── backend/
│   ├── app/
│   │   ├── api/          # Health, auth dependencies, and v1 routers
│   │   ├── core/         # Config, encryption, exceptions, security, storage
│   │   ├── database/     # SQLAlchemy Base & session setup
│   │   ├── models/       # 8 SQLAlchemy model modules (42 domain tables)
│   │   ├── repositories/ # Database query helpers
│   │   ├── schemas/      # Pydantic v2 request/response schemas
│   │   └── services/     # Auth, patient, doctor, consent, reports, reminders, AI
│   ├── migrations/       # Alembic revisions 0001 -> 0004
│   ├── scripts/          # Admin creation & DB inspection scripts
│   ├── tests/            # Pytest suite (runs against midiviai_test)
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/          # Axios client + JWT refresh interceptor
    │   ├── components/   # Layout sidebar & ProtectedRoute
    │   ├── context/      # AuthContext
    │   ├── pages/        # Login, Register, Patient & Doctor pages
    │   └── utils/        # Browser & voice notification helpers
    ├── .env.example
    ├── vite.config.js
    └── package.json
```

## Backend Installation
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Fill in `DB_USER`, `DB_PASSWORD`, `FIELD_ENCRYPTION_KEY`, `JWT_SECRET_KEY`, and optionally `AI_API_KEY` in `backend/.env`.

## MySQL Database Setup
Create the application and test databases (MySQL 8.0+):
```sql
CREATE DATABASE midiviai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE midiviai_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```
Apply Alembic migrations:
```bash
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## Frontend Installation
```bash
cd frontend
npm install
copy .env.example .env.local
```
Leave `VITE_API_BASE_URL` empty during local development (Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`) or same-origin production deployments. Set it to your API origin (e.g., `https://api.example.com`) when deploying frontend and backend on separate domains.

## Running Instructions
**Backend** (from `backend/`):
```bash
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
**Frontend** (from `frontend/`):
```bash
npm run dev
```
Production build: `npm run build` (outputs static files to `frontend/dist/`).

## API Endpoint Overview
- **Health**: `GET /health`, `GET /health/db`
- **Auth (`/api/v1/auth`)**: `POST /register`, `POST /login`, `POST /refresh`, `GET /me`
- **Patient Profile (`/api/v1/patients/me`)**: `GET`, `PUT`
- **Clinical Records (`/api/v1/patients/me/*`)**: CRUD for `emergency-contacts`, `medical-history`, `allergies`, `surgeries`, `hospitalizations`, `vaccinations`
- **Consents (`/api/v1/patients/me/consents`)**: `GET`, `POST`, `GET /{id}`, `PUT /{id}/revoke`
- **Medical Reports & AI**: `GET /api/v1/report-categories`, `GET/POST /api/v1/patients/me/reports`, `GET/DELETE .../reports/{id}`, `GET .../download`, `POST/GET .../ai-summary`
- **Reminders (`/api/v1/patients/me/reminders`)**: `GET`, `POST`, `GET/PUT/DELETE /{id}`, `PUT /{id}/complete`
- **Doctors (`/api/v1/doctors`)**: `POST /register`, `GET/PUT /me`, `GET/POST /me/verification`, `GET /me/patients`, and consented read/download routes
- **Admin (`/api/v1/admin/doctors`)**: `GET /pending`, `GET /{id}`, `POST /{id}/approve`, `POST /{id}/reject`

Interactive Swagger UI is available at `http://127.0.0.1:8000/docs`.

## Testing Instructions
**Backend** (always runs against `midiviai_test`, never `midiviai_db`):
```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
**Frontend**:
```bash
cd frontend
npm run build
npm run lint
```

## Security Considerations
- Passwords hashed with **Argon2id**; opaque refresh tokens stored as **SHA-256** hashes with reuse detection.
- Sensitive database columns encrypted with **AES-256-GCM** (`FIELD_ENCRYPTION_KEY`).
- Uploaded reports validated by extension, MIME type, magic bytes, and size, stored in private storage outside any static mount, with path-traversal protection.
- Strict patient ownership enforcement, verified-doctor checks, and consent logging (`report_access_logs`).
- API keys (`AI_API_KEY`, `JWT_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`) reside exclusively in backend `.env` (gitignored).

## Known Limitations
- **Live AI Summaries**: Requires a valid `AI_API_KEY` (or `GEMINI_API_KEY`) in `backend/.env`.
- **Browser Notifications & Voice Alerts**: Rely on Web Notifications and Web Speech APIs; they only fire while the app is open in the browser (no Service Worker / Web Push server).
- **Local Report File Encryption**: Uploaded files on disk are stored privately but are not encrypted at rest; use encrypted block storage or private object storage (e.g., S3/GCS with SSE) in production.
- **Admin / Consent UI**: Dedicated frontend pages for Patient Consent management, Doctor Registration, and Admin Verification are not yet built (all endpoints exist on the backend).
- **Local OCR**: `tesseract` is not required; when absent, scanned PDFs and images are processed directly by the multimodal AI provider.
