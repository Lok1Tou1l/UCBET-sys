# PROGRES 2.0 — Project Overview

**Presentation brief · Local proof of concept · 2 December 2026**

PROGRES 2.0 is a modular university-operations platform demo. It brings admissions, student records, and renovation management into one staff experience, with a portal and backend APIs available through a single local URL.

> **Demo-data notice:** Screenshots and sample records are synthetic. They are not official university records or real applicant data.

## At a glance

- **Portal:** Next.js landing page at `/`.
- **Staff modules:** React, Vite, and TypeScript app at `/staff/`.
- **API:** FastAPI at `/api/v1`, including admissions, student-records, and renovation endpoints.
- **Unified local entry point:** [http://127.0.0.1:8080](http://127.0.0.1:8080); API documentation at [/docs](http://127.0.0.1:8080/docs).
- **Interface:** French and Arabic, with a demo-role selector and mock/real API setting for debugging.

## Architecture

```mermaid
flowchart LR
    Browser["Presenter browser<br/>127.0.0.1:8080"]
    Proxy["Local single-origin proxy"]
    Portal["Next.js portal<br/>/"]
    Staff["React + Vite staff UI<br/>/staff/"]
    API["FastAPI<br/>/api/v1"]
    Auth["Role-aware API auth"]
    Admissions["Admissions demo APIs<br/>in-memory sample state"]
    Records["Student Records APIs<br/>seeded local data + read-only catalogue"]
    Renovation["Renovation APIs<br/>projects, contractors, progress, documents"]
    Core["Grades and transcript APIs"]

    Browser --> Proxy
    Proxy --> Portal
    Proxy --> Staff
    Proxy --> API
    Staff --> API
    API --> Auth
    API --> Admissions
    API --> Records
    API --> Renovation
    API --> Core
```

The local proxy routes the portal, staff UI, API, and API docs through the same origin. The staff frontend calls the backend in real-API mode; Settings keeps the mock mode available for debugging or surfaces that are not backed by a live API.

## Modules to present

| Area | Demo capability | Data and status |
|---|---|---|
| **Admissions & registration** | Dashboard, application queue and detail, registrar decisions, registrations, and sample certificates. | Protected development/test APIs with synthetic, in-memory state; it resets when the API restarts. |
| **Student Records (LMD)** | Dashboard and analytics, academic structure, student search, results, and student files. | Protected APIs use local seeded demo rows; the academic catalogue is read-only fixture data. |
| **Renovation & contractors** | Project and contractor lists/details, status and progress tracking, assignments, and project documents. | Protected API backed by the local demo database and file storage. |
| **Grades & transcripts** | Grade workflows and transcript endpoints. | Backend APIs are present; there is not yet a dedicated staff screen in this demo. |
| **Identity & accounts** | Login and account-import surface. | Partial frontend/backend coverage; production identity and authorization scopes remain future work. |

### Demo roles

- **`registrar`** — admissions workflow and student-records read access.
- **`dept_head`** — student-records management and admissions view access.
- **`sys_admin`** — renovation screens and management.

Use **Settings → Rôle de démonstration** to switch roles. The app intentionally gates modules by role rather than granting every screen to one demo account.

## Suggested 5-minute walkthrough

1. **Start at the staff Settings page** — show the real API connection and the role selector.
2. **Admissions (`registrar`)** — open the dashboard, point out application totals and queues, then visit an application and its decision history.
3. **Student Records (`registrar` or `dept_head`)** — show the LMD dashboard, then open student search or the academic-structure catalogue.
4. **Renovation (`sys_admin`)** — highlight project counts and progress, open the project list, then show progress history and contractor assignments.
5. **Close on integration** — show the API documentation and explain that each module is routed through the same local origin.

For a quick live start, open [http://127.0.0.1:8080/staff/settings](http://127.0.0.1:8080/staff/settings), choose the role for the module, and navigate using the staff sidebar.

## Screenshots

All captures are from the local staff app and use synthetic presentation data.

### Renovation dashboard

Project totals, status distribution, recent work, and progress trends.

![Renovation dashboard](./01-renovation-dashboard.png)

### Renovation projects

Search and filter the project list by status, location, and contractor.

![Renovation project list](./02-renovation-projects.png)

### Renovation progress

Current work to follow and the history of dated progress updates.

![Renovation progress tracking](./03-renovation-progress.png)

### Admissions dashboard

Synthetic application volumes, review states, and recent registrar activity.

![Admissions dashboard](./04-admissions-dashboard.png)

### Student Records dashboard

Demo student counts, enrolment summaries, and LMD analytics.

![Student Records dashboard](./05-records-dashboard.png)

### Settings and debugging

Role switching, language selection, and real-API connection status.

![Demo settings](./06-demo-settings.png)

## Demo boundaries

- Admissions sample state is in memory and resets when the backend restarts.
- Student names, application records, and renovation projects shown here are synthetic.
- The development-token option is for local testing only. `M4_AUTH_DEV_LOGIN_ENABLED=true` must not be used in production.
- Department, faculty, class, and session scope enforcement is not complete; this proof of concept is not a production authorization deployment.
