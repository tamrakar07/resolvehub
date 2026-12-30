# ResolveHub — IT Helpdesk & Ticket Management System

A full-stack helpdesk application where employees raise IT tickets, admins
assign them to support agents, and agents resolve them — with role-based
access, priorities, SLA due dates, comments, an activity history, and a
dashboard with ticket analytics.

Built as a portfolio project by **Anjali Tamrakar**
([GitHub](https://github.com/tamrakar07) ·
[LinkedIn](https://www.linkedin.com/in/anjali-tamrakar/)) to demonstrate
production-style full-stack development with Python and React.

## Live Demo

**[resolvehub-five.vercel.app](https://resolvehub-five.vercel.app)** — demo logins are shown on the sign-in page (password `demo1234`).
Backend API: [resolvehub-api-2sme.onrender.com/docs](https://resolvehub-api-2sme.onrender.com/docs)

> Free-tier hosting: the backend may take ~50 seconds to wake on the first request.

## Features

- **Authentication** — register/login with JWT tokens and bcrypt-hashed passwords
- **Role-based access** — three roles with different permissions:
  - *Employee*: raise tickets, view/comment on their own tickets, close/reopen
  - *Agent*: view all tickets, assign, change status, comment
  - *Admin*: everything an agent can do, plus delete tickets
- **Ticket lifecycle** — Open → In Progress → Resolved → Closed, with
  category (hardware, software, network, access, email, other) and
  priority (low, medium, high, critical)
- **SLA tracking** — automatic due date by priority (critical: 4 hours,
  high: 24 hours, medium: 3 days, low: 7 days); overdue tickets are
  highlighted in the UI and counted on the dashboard
- **Search, filters, pagination** — by text, status, priority, category,
  assignee, unassigned and overdue
- **Comments & activity history** — every ticket has a discussion thread and
  an audit trail of who did what, and when
- **Dashboard analytics** — totals by status/priority/category, overdue and
  unassigned counts, agent workload, recent tickets
- **REST API with Swagger/OpenAPI docs** — interactive documentation at `/docs`
- **Input validation** — Pydantic schemas on every endpoint; public
  registration can never create an admin/agent account

## Tech Stack

| Layer    | Technology                                             |
|----------|--------------------------------------------------------|
| Frontend | React 18, Vite, plain CSS (responsive, no framework)   |
| Backend  | Python, FastAPI, SQLAlchemy 2, Pydantic 2              |
| Auth     | JWT (PyJWT), bcrypt password hashing                   |
| Database | SQLite for local development, PostgreSQL in production |
| Tests    | pytest + FastAPI TestClient                            |
| Deploy   | Render (backend + PostgreSQL), Vercel (frontend)       |

## Architecture

```
resolvehub/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, router registration
│   │   ├── database.py        # Engine/session (SQLite or PostgreSQL via DATABASE_URL)
│   │   ├── models.py          # User, Ticket, Comment, Activity
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── security.py        # bcrypt hashing, JWT, role dependencies
│   │   └── routers/
│   │       ├── auth.py        # /auth/register, /auth/login, /auth/me
│   │       ├── tickets.py     # Ticket CRUD, assign, status, comments, activity
│   │       ├── users.py       # User list for assignment (admin/agent)
│   │       └── dashboard.py   # /dashboard/stats
│   ├── seed.py                # Demo users + sample tickets
│   ├── tests/test_api.py      # pytest suite
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx            # Login, dashboard, ticket list/detail, create ticket
        ├── api.js             # API client with JWT handling
        └── styles.css         # Professional theme (solid colours)
```

Request flow: React app → REST API (JSON + `Authorization: Bearer <JWT>`) →
FastAPI routers → SQLAlchemy → SQLite/PostgreSQL. Every ticket change also
writes an `Activity` row, which powers the audit history.

## Screenshots

> Add screenshots here after running the app locally:
>
> - `docs/screenshots/login.png` — sign-in page with demo accounts
> - `docs/screenshots/dashboard.png` — dashboard as admin
> - `docs/screenshots/tickets.png` — ticket list with filters
> - `docs/screenshots/ticket-detail.png` — ticket detail, comments, activity
>
> Tip: log in as the demo admin, take the screenshots, save them in
> `docs/screenshots/`, then replace this section with
> `![Dashboard](docs/screenshots/dashboard.png)` etc.

## Demo Accounts

After running the seed script, these **demo-only** accounts exist
(password for all: `demo1234`). The login page also has one-click demo
buttons. Never use these credentials in a real deployment.

| Role     | Email                        | Password  |
|----------|------------------------------|-----------|
| Admin    | `admin@resolvehub.demo`      | `demo1234` |
| Agent    | `agent@resolvehub.demo`      | `demo1234` |
| Agent    | `rahul@resolvehub.demo`      | `demo1234` |
| Employee | `employee@resolvehub.demo`   | `demo1234` |
| Employee | `sneha@resolvehub.demo`      | `demo1234` |

All seeded tickets and users are sample/demo data.

## Running Locally

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # optional; defaults work for local dev
python seed.py              # creates demo users + sample tickets
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env        # VITE_API_URL=http://localhost:8000
npm run dev
```

Open http://localhost:5173 and use a demo account above.

### 3. Tests

```bash
cd backend
python -m pytest tests -v
```

## API Overview

| Method | Endpoint                     | Who           | Purpose                              |
|--------|------------------------------|---------------|--------------------------------------|
| POST   | `/auth/register`             | Public        | Create employee account, returns JWT |
| POST   | `/auth/login`                | Public        | Login, returns JWT                   |
| GET    | `/auth/me`                   | Any user      | Current user profile                 |
| GET    | `/users?role=agent`          | Admin, Agent  | List users for assignment            |
| GET    | `/tickets`                   | Any user      | List/search/filter/paginate tickets  |
| POST   | `/tickets`                   | Any user      | Raise a ticket (SLA auto-set)        |
| GET    | `/tickets/{id}`              | Owner/Agent/Admin | Ticket detail                    |
| PATCH  | `/tickets/{id}`              | Owner/Agent/Admin | Edit ticket fields               |
| DELETE | `/tickets/{id}`              | Admin         | Delete ticket                        |
| POST   | `/tickets/{id}/assign`       | Admin, Agent  | Assign/unassign ticket               |
| PATCH  | `/tickets/{id}/status`       | Role-aware    | Change status (employees: close/reopen own) |
| GET/POST | `/tickets/{id}/comments`   | Owner/Agent/Admin | List/add comments                |
| GET    | `/tickets/{id}/activity`     | Owner/Agent/Admin | Audit history                    |
| GET    | `/dashboard/stats`           | Any user      | Dashboard analytics (scoped by role) |

Full request/response schemas are in the Swagger docs at `/docs`.

## Deployment Guide

### Backend on Render (with PostgreSQL)

1. Push this repository to GitHub.
2. On [Render](https://render.com), create a **PostgreSQL** database and copy
   its *Internal Database URL*.
3. Create a **Web Service** from the repo:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Environment variables:
   - `DATABASE_URL` = the PostgreSQL URL from step 2
   - `SECRET_KEY` = a long random string (never reuse the dev default)
   - `CORS_ORIGINS` = your Vercel frontend URL, e.g. `https://resolvehub.vercel.app`
5. After the first deploy, seed demo data once from Render's shell:
   `python seed.py` (optional, for the public demo).

### Frontend on Vercel

1. On [Vercel](https://vercel.com), import the GitHub repo.
2. Set **Root Directory** to `frontend` (framework preset: Vite).
3. Environment variable: `VITE_API_URL` = your Render backend URL,
   e.g. `https://resolvehub-api.onrender.com`
4. Deploy, then update the backend's `CORS_ORIGINS` on Render to the final
   Vercel URL and redeploy the backend.

> Note: free-tier Render services sleep when idle, so the first request after
> a break can take ~30–60 seconds. That is normal for a demo deployment.

## Environment Variables

Backend (`backend/.env`, see `.env.example`):

| Variable | Purpose | Local default |
|----------|---------|---------------|
| `DATABASE_URL` | SQLite or PostgreSQL connection string | `sqlite:///./resolvehub.db` |
| `SECRET_KEY` | JWT signing key | dev-only placeholder — change in production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | `1440` (24 hours) |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173,...` |

Frontend (`frontend/.env`, see `.env.example`):

| Variable | Purpose | Local default |
|----------|---------|---------------|
| `VITE_API_URL` | Backend base URL | `http://localhost:8000` |

## Résumé Bullet Suggestions

Honest bullets you can use once you have run and understood the project:

- Built **ResolveHub**, a full-stack IT helpdesk system (React, FastAPI,
  SQLAlchemy, PostgreSQL-ready) with role-based access for admins, agents
  and employees
- Designed REST APIs for the complete ticket lifecycle — creation,
  assignment, status workflow, comments and audit history — with JWT
  authentication, bcrypt password hashing and Pydantic validation
- Implemented SLA-based due dates by priority, overdue tracking, and a
  dashboard showing tickets by status/priority/category plus agent workload
- Added search, multi-field filtering and pagination to ticket listing;
  covered auth, ticket creation and role permissions with pytest tests
- Deployed the frontend on Vercel and the API on Render with environment-
  based configuration and CORS

## Future Improvements

- Email notifications on assignment/status change
- File attachments on tickets
- Alembic database migrations
- Refresh tokens and password reset flow
- CSV export of ticket reports
