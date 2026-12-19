# IPO Tracker Pro

A full-stack, personalized Indian IPO tracking and portfolio management platform built for NSE & BSE investors (`INR ₹`, `Asia/Kolkata`).

> **DEMO DATA & DISCLAIMER:** When `DEMO_MODE=true`, the backend seeds clearly labeled fictional **DEMO DATA** (companies, GMP snapshots, subscription multiples, financials, and sample family accounts) so every dashboard chart, filter, and calculation works immediately.
> - **GMP (Grey Market Premium)** is **unofficial, unregulated, and speculative** — never treat it as a guaranteed listing price or actual exchange price.
> - **Allotment tracking** is manual-verification based using official registrar links unless an authorized registrar API is configured.
> - The platform **never** stores broker passwords, UPI PINs, or banking credentials, never scrapes prohibited sites, and never submits automated IPO orders.

---

## Architecture & Tech Stack

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, Shadcn/UI-style accessible components, Lucide React, Recharts, React Router v6, TanStack Query, React Hook Form, Zod, WebSocket live updates, Dark/Light mode, Mobile-responsive sidebar drawer.
- **Backend (`backend/`)**: Python 3.12, FastAPI, REST API + WebSockets, SQLAlchemy 2.x, Alembic migrations, Pydantic v2, JWT authentication (`PyJWT`), `bcrypt` (with `scrypt` fallback), Fernet encryption for optional sensitive fields, PII-redacting logging, security headers middleware, sliding-window rate limiting.
- **Database**: PostgreSQL (primary production target via `docker-compose.yml` & `DATABASE_URL`) with SQLite fallback for zero-setup local dev and automated `pytest` tests.

### Database Schema (19 Tables)
1. `users`
2. `applicant_profiles`
3. `demat_accounts`
4. `brokers`
5. `ipos`
6. `ipo_financials`
7. `ipo_gmp_history`
8. `ipo_subscription_history`
9. `ipo_documents`
10. `ipo_applications`
11. `allotment_records`
12. `ipo_watchlists`
13. `portfolio_transactions`
14. `notifications`
15. `user_alerts`
16. `admin_users`
17. `audit_logs`
18. `data_sources`
19. `sync_logs`

---

## Quick Start (Local Development)

### 1. Environment Variables
Copy `.env.example` to `.env` and update secrets before production use:
```powershell
Copy-Item .env.example .env
```

### 2. Backend (FastAPI)
```powershell
cd backend
python -m pip install -r requirements.txt
# Run Alembic migrations (optional — app also creates tables on startup in dev)
python -m alembic upgrade head
# Start the API server
python -m uvicorn app.main:app --reload --port 8000
```
- API Docs (Swagger UI): `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

> **Windows Note:** On systems with Application Control policies blocking freshly downloaded Cython `.pyd` extensions in SQLAlchemy 2.1+, `backend/app/__init__.py` automatically sets `DISABLE_SQLALCHEMY_CEXT=1`.

### 3. Frontend (React + Vite)
Requires **Node.js 18+** (or 20+) and `npm`:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Demo Accounts (Seeded when `DEMO_MODE=true`)
- **Investor:** `investor@ipotrackerpro.app` / `Investor@123!`
- **Admin:** `admin@ipotrackerpro.app` / `Admin@12345!`

---

## Docker Compose (PostgreSQL + Backend + Frontend)
```powershell
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

## Running Automated Tests
```powershell
cd backend
python -m pytest -v app/tests
```
Covers:
- Health & security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`)
- Registration, duplicate email rejection, login, invalid credentials, `/me`, refresh token flow
- Strict user data isolation & PAN/Demat/UPI masking (no ciphertext/hashes leaked)
- Duplicate application prevention (same IPO + applicant + category) & explicit multi-category override
- Allotment auto-creation & manual status update synchronization
- Portfolio P&L formulas (full sell, partial sell, brokerage, taxes, unrealized mark-to-market, validation errors)
- Admin RBAC enforcement (`403` for non-admin), GMP update + audit log + alert trigger
- Dashboard summary, calendar events, GMP disclaimer, subscriptions, analytics, 404 handling

---

## Modular Data Providers (Live API Ready)
All external integrations sit behind abstract interfaces in `backend/app/providers/`:
- `base.py` — Provider interfaces (`IPO_INFO`, `GMP`, `SUBSCRIPTION`, `FINANCIALS`, `ALLOTMENT`, `LISTING_PRICE`)
- `live_adapters.py` — Credential-gated adapters for NSE/BSE, authorized market data APIs, and registrar portals (never scrapes prohibited websites or invents live data)
- `registry.py` — Centralized `DataProviderService`

Required environment variables when enabling authorized live feeds:
- `DATA_PROVIDER_MODE=live`
- `NSE_API_BASE_URL`, `NSE_API_KEY`
- `BSE_API_BASE_URL`, `BSE_API_KEY`
- `AUTHORIZED_MARKET_DATA_API_URL`, `AUTHORIZED_MARKET_DATA_API_KEY`
- `REGISTRAR_STATUS_API_URL`, `REGISTRAR_STATUS_API_KEY`
- Optional Google OAuth: `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REDIRECT_URI`
