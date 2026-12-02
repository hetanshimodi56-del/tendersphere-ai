# TenderSphere AI — Enterprise India E-Procurement & Tender Intelligence Platform

A full-stack, AI-assisted Tender Discovery, E-Procurement, Bid Evaluation, EMD Finance, Document Vault, CRM, and Analytics platform designed for Indian procurement workflows.

## Architecture & Tech Stack

- **Backend**: Python 3.12 + Flask REST API + SQLAlchemy ORM + Flask-Migrate (Alembic) + PyJWT RBAC
- **Database**: PostgreSQL 16 (production / Docker) with SQLite fallback for zero-dependency local dev
- **Frontend**: React 18 + Vite + Tailwind CSS (Responsive Dark & Light UI)
- **Document & Export Engines**: `pypdf`, `python-docx`, `openpyxl` (Excel `.xlsx`), `reportlab` (PDF)

## Implemented Modules (All 18)

1. **Authentication & Role Management**: Login, logout, session versioning, self-registration, OTP email verification, forgot/reset password, user profile, and 6 RBAC roles.
2. **Tender Discovery & Management**: Pan-India search by tender ID, keyword, state, city, department, category, value range, closing date, sorting, pagination, and saved favourites.
3. **AI Tender Assistant**: Natural-language search, grounded Q&A over tenders, corrigendums, and extracted document text, plus advisory human-review disclaimers.
4. **AI Document Intelligence**: Upload PDF/DOCX/TXT documents, extract text, parse EMD/tender fee/deadlines/eligibility/certificates/clauses, flag missing data, compare documents, and keep processing history.
5. **Tender Authority Management**: Create, edit, publish, extend deadlines, cancel tenders, manage departments/categories, assign evaluators, and review bids.
6. **Corrigendum & Amendment Tracker**: Publish corrigendums, attach amendment files, track field-by-field old vs. new `AmendmentHistory` diffs, auto-transition `Published` -> `Amended`, and notify interested bidders.
7. **Company & Bidder Management**: Company profile with CIN, GSTIN, PAN, MSME/Udyam flag, state/city, turnover, experience, and certifications.
8. **Bid Management System**: Online technical + financial bid submission, EMD/fee reference tracking, deadline validation, bid withdrawal prior to deadline, and financial sealing from technical evaluators during active bidding.
9. **EMD & Finance Management**: Track EMD deposits, tender fees, MSME exemptions, verification, refunds, and immutable `transactions` ledger (with Razorpay/PayU credential configuration).
10. **Technical & Financial Evaluation**: Eligibility & document verification checklists, scoring (0–100), L1/L2/L3 financial ranking, remarks, and authority approval workflow.
11. **CRM & Company Relationship Management**: Company enquiries, lead pipeline (`New` -> `Converted`), follow-up dates, and communication history.
12. **Document Vault**: Categorized storage (`tender_document`, `company_certificate`, `gst_document`, `bid_document`), expiry date alerts, extracted-text preview, and access-controlled downloads.
13. **Notification & Alert Management**: In-app inbox, unread counter, bulk mark-read, automated 7-day closing reminders, and optional SMTP email dispatch.
14. **Analytics & Reporting**: Live database metrics, state-wise & department-wise visualizations, and **PDF**, **Excel (.xlsx)**, and **CSV** report exports.
15. **Super Admin Dashboard**: Manage users, role-permission matrix, departments, categories, complaints/grievances, and audit trails.
16. **Public Viewer Portal**: Unauthenticated portal at `/portal` exposing published public notices without leaking private bidder data.
17. **Security & Audit Management**: Password hashing, JWT session versioning, upload extension/size checks, security response headers, IP-tagged audit logs, and JSON backup exports.
18. **System Settings & Administration**: Configurable general, website, SMTP email, AI API, payment gateway, notification, backup settings, and `/api/health` monitoring.

## Local Quick Start (Windows PowerShell)

### 1. Start PostgreSQL (Optional via Docker)

```powershell
docker compose up -d db
```

*(For quick local runs without PostgreSQL, set `DATABASE_URL=sqlite:///tendersphere.db` in `backend\.env`.)*

### 2. Backend Setup, Migrations, Seed & Tests

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m pytest -v
python seed.py
python app.py
```

Backend runs on `http://127.0.0.1:5000` (health check: `http://127.0.0.1:5000/api/health`).
Standalone PostgreSQL DDL is available at [backend/schema_postgres.sql](file:///c:/tendersphere/backend/schema_postgres.sql).

### 3. Frontend Setup & Run

```powershell
cd frontend
npm.cmd install
copy .env.example .env
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Open **http://127.0.0.1:5173/** (or **http://127.0.0.1:5173/portal** for the Public Viewer Portal).

## Demo Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| Super Admin | `admin@tendersphere.local` | `Admin@12345` |
| Tender Authority | `authority@tendersphere.local` | `Authority@123` |
| Company / Bidder | `bidder@tendersphere.local` | `Bidder@12345` |
| Technical Evaluator | `tech.eval@tendersphere.local` | `Eval@12345` |
| Financial Evaluator | `fin.eval@tendersphere.local` | `Eval@12345` |
| Public Viewer | `viewer@tendersphere.local` | `Viewer@12345` |

## External Integration Credentials (Optional)

Configure these in `backend\.env` or **Super Admin -> System Settings** (never in frontend code):

- **AI LLM Synthesis**: `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_API_BASE` (built-in grounded engine runs when blank).
- **SMTP Email Alerts**: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.
- **Payment Gateway**: `PAYMENT_GATEWAY_PROVIDER`, `PAYMENT_GATEWAY_KEY_ID`, `PAYMENT_GATEWAY_KEY_SECRET` (sandbox ledger mode runs when blank).

See [DEPLOYMENT.md](file:///c:/tendersphere/DEPLOYMENT.md) for production PostgreSQL, Gunicorn/Nginx, static/media serving, and backup instructions.
