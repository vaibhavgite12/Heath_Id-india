# Setup and migrations

Needs Python 3.10+ and MySQL 8.0.16+. Run commands from the `backend` folder.
If you already have a `backend` folder, unzip somewhere else first and compare before copying.

## 1. Install
Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env

macOS / Linux:

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

## 2. Fill in `.env`
Add your MySQL user and password, and generate the two keys using the commands written in the file.
If you already have a `.env`, add the missing lines to it instead of replacing it.

## 3. Inspect before changing anything (read-only)

    python scripts/inspect_db.py

- Database missing: in MySQL run `CREATE DATABASE midiviai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;`
- Database empty: continue.
- Database has tables: **back it up first**. If any are marked "same name as a MediVault table", or there is already an `alembic_version` table, stop and review them. The migration refuses to run on a name clash.

## 4. Create the tables

    alembic upgrade head
    alembic current        # expect 0002 (head)
    alembic check          # expect: No new upgrade operations detected

Alternative without Alembic (empty database only), inside the `mysql` client: `SOURCE sql/init_midiviai_db.sql;`
Use one method, not both.

## 5. Create your admin account

    python scripts/create_admin.py

## 6. Run the API

    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/health/db and expect `{"status":"ok","migration":"0002"}`.

## 7. Tests
Create a separate database and give your user rights on it:

    CREATE DATABASE midiviai_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

Then run `python -m pytest`. Test rows are rolled back; never point `TEST_DB_NAME` at real data.

## 8. Least-privilege account (recommended before real use)
Follow the comments in `sql/grants.sql`.

## Changing the schema later
1. Edit the models.
2. `alembic revision --autogenerate -m "describe change"`
3. Read the new file in `migrations/versions/` and correct it. Autogenerate misses some things, including views and check constraints.
4. Back up, then `alembic upgrade head`.
5. `python scripts/generate_docs.py`

## Rolling back
`alembic downgrade -1` or `alembic downgrade base`. It refuses when tables contain data.
`ALLOW_DESTRUCTIVE_DOWNGRADE=1` overrides this and permanently deletes data: use only on a throwaway database.
MySQL cannot roll back a failed schema change, so always back up first.
