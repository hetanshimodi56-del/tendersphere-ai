# TenderSphere AI — Production Deployment Guide

## 1. PostgreSQL Setup & Migrations

Create a dedicated PostgreSQL 16 database and least-privilege role:

```sql
CREATE USER tendersphere WITH PASSWORD 'STRONG_DB_PASSWORD';
CREATE DATABASE tendersphere OWNER tendersphere;
```

Set `DATABASE_URL` in `backend/.env`:

```env
DATABASE_URL=postgresql://tendersphere:STRONG_DB_PASSWORD@db-host:5432/tendersphere
```

Initialize schema using either Alembic migrations or the compiled DDL script:

```bash
cd backend
flask --app app.py db upgrade
# OR apply standalone DDL directly:
psql "$DATABASE_URL" -f schema_postgres.sql
```

## 2. Production Security Configuration

In `backend/.env`:

- Set `FLASK_ENV=production` and `FLASK_DEBUG=0`.
- Generate strong random 64+ character strings for `SECRET_KEY` and `JWT_SECRET_KEY`.
- Restrict `CORS_ORIGINS` strictly to your HTTPS frontend domain (e.g. `https://tenders.yourdomain.in`).
- Remove or rotate all seeded demo user passwords before opening access.

## 3. Running the Backend (WSGI Server)

Install `gunicorn` (Linux) or `waitress` (Windows):

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

## 4. Building Frontend & Nginx Reverse Proxy

Build static assets:

```bash
cd frontend
npm ci
npm run build
```

Serve `frontend/dist/` directly via Nginx and proxy `/api/` to Gunicorn on `127.0.0.1:5000`:

```nginx
server {
    listen 443 ssl http2;
    server_name tenders.yourdomain.in;

    client_max_body_size 20M;

    root /var/www/tendersphere/frontend/dist;
    index index.html;

    location / {
        try_files $uri /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 5. Uploaded Media & Backups

- **Document Vault Uploads**: Stored in `backend/uploads/` with UUID-prefixed filenames. Mount `backend/uploads/` on persistent encrypted storage in production.
- **PostgreSQL Automated Daily Backup**:
  ```bash
  pg_dump -Fc "$DATABASE_URL" > /backups/tendersphere_$(date +%F).dump
  ```
- **In-App JSON Snapshot Backup**: Super Admins can download a full structured snapshot via `GET /api/admin/backup` (or **System Settings -> Export JSON Backup**).
