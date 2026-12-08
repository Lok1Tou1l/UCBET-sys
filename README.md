# UCBET 4.0

Next.js frontend + FastAPI backend.

## Run locally
```powershell
# Backend
Set-Location backend
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe -m app.seed
# Only for Vite real-API development; never enable this in production.
$env:M4_AUTH_DEV_LOGIN_ENABLED = "true"
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload

# Next.js frontend (new terminal)
Set-Location frontend
npm install
npm run dev

# UCBET 4.0 staff modules frontend (new terminal; mock mode stays enabled by default)
Set-Location frontend\progres-modules
npm install
npm run dev
```

The main FastAPI app serves both the core API and Renovation endpoints under
`/api/v1/renovation`. It accepts browser requests from the Next.js (`:3000`) and Vite
(`:5173`) development origins. Copy `.env.example` to `backend/.env` for local settings.
The Renovation schema is created automatically only in development/test; production
deployments still require managed schema migrations.

The chatbot is available in both authenticated frontend shells. Set `GEMINI_API_KEY`
in `backend/.env` and restart FastAPI to enable Gemini; until configured, chat requests
return a clear setup error. The `GEMINI_MODEL` setting defaults to `gemini-2.5-flash`.
The assistant sends the user's messages and a generated route/schema inventory to Gemini,
never database records or connection strings. Use the download button in the chat panel to
export the inventory as `ucbet-website-structure.json`.

The Next.js app uses the real API by default. The Vite app keeps its in-browser mock
adapter as the default debugging mode; its Settings page reports the API mode and
connection status. Setting `VITE_USE_MOCK=false` switches it to the real API and uses a
development role token. Admissions and the Records academic catalogue now have
development/test-only synthetic endpoints for presentation data. Student Records also
provides protected dashboard, results analytics, search, filters, and student-file
endpoints backed by synthetic data. Seed the synthetic database rows from `backend/` with
`python -m app.student_records_demo --confirm-demo-data` (local SQLite only). Renovation
dashboard, project and contractor management, assignment and progress feeds, and protected
document operations are connected to the Renovation API. Use the `sys_admin` demo role to
open the module in the staff frontend.

The Next.js homepage is the portal landing page. It links to the academic login, the
staff-modules frontend (configured with `NEXT_PUBLIC_PROGRES_MODULES_URL`), and API docs,
and summarizes which backend areas currently have frontend coverage.

For a single local entry point, start the backend on port 8000, the Next.js portal on
port 3000, and the Vite staff frontend on port 5173, then run `node scripts/dev-proxy.mjs`.
Open `http://127.0.0.1:8080`; `/staff/` serves the staff frontend, and `/api/` plus `/docs`
route to the backend through that same origin. Configure the staff frontend with
`VITE_APP_BASE_PATH=/staff/`, `VITE_API_BASE_URL=/api/v1`, and `VITE_USE_MOCK=false`;
configure the portal with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8080/api/v1` and
`NEXT_PUBLIC_PROGRES_MODULES_URL=http://127.0.0.1:8080/staff/`.

Seed synthetic records for the database-backed demo modules from `backend/` with
`python -m app.seed_demo_data --confirm-demo-data`. This is restricted to local SQLite
databases and is safe to rerun. It creates demo users, student/grade records, and
Renovation contractors/projects/progress. Admissions now has development/test-only synthetic endpoints for its dashboard, application
queue/detail, registrar decisions, registrations, and sample certificates. Its state is
in-memory and resets when the API restarts; it is not a production admissions database.
Student Records also has a read-only synthetic academic catalogue for hierarchy, programs,
semesters, teaching units, and subjects. Those fixtures are presentation data, not official
university records. The student self-service pre-registration form reads and saves synthetic
programs and draft applications in the local database; apply Alembic migrations and rerun
`python -m app.seed_demo_data --confirm-demo-data` to create the demo application records.

## Roles

The shared role IDs are `student`, `teacher`, `registrar`, `dept_head`, `sys_admin`,
`scanning_service`, and `public_verifier`. In the hackathon demo, `dean` and
`jury_member` normalize to `dept_head`; legacy `admin` normalizes to `sys_admin`.
Machine and public-verifier identities are not created through interactive user import.

Role checks are in place for account import, grade entry/validation, and transcript access.
Department, faculty, class, and session scope enforcement is not yet available in the
backend data model, so these checks alone are not production-ready authorization.
