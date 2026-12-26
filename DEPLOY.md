# Deployment Guide — Mr. K Nuts and Seeds

## Option 1: Vercel Services (Recommended — Unified Frontend + FastAPI Backend)

This repository includes a root [`vercel.json`](vercel.json) configured for **Vercel Services**:
- `backend` (`backend/`, `framework: "fastapi"`, `entrypoint: "app.main:app"`) — routed at `/api/(.*)` and `/uploads/(.*)`
- `frontend` (`frontend/`, `framework: "vite"`) — routed at `/(.*)`

### Required Vercel Project Environment Variables
Set these in **Vercel Project Settings -> Environment Variables**:
- `DATABASE_URL`: Managed PostgreSQL connection string (Neon / Supabase / RDS), e.g. `postgresql+psycopg2://...`
- `JWT_SECRET_KEY`: Strong 64-character random secret
- `CLOUDINARY_URL` (or `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`) — required for persistent image uploads in serverless environments
- `DEFAULT_ADMIN_EMAIL` & `DEFAULT_ADMIN_PASSWORD`

### Local Multi-Service Testing
```bash
vercel dev
```

---

## Option 2: Docker Compose (PostgreSQL 16 + FastAPI + Nginx React)

1. Set production secrets in your environment or root `.env`:
   - `POSTGRES_PASSWORD=<strong-password>`
   - `JWT_SECRET_KEY=<64-char-random-hex>`
   - `CORS_ORIGINS=https://yourdomain.com`
   - `CLOUDINARY_URL=cloudinary://<api_key>:<api_secret>@<cloud_name>`
   - `DEFAULT_ADMIN_EMAIL` & `DEFAULT_ADMIN_PASSWORD`

2. Launch:
   ```bash
   docker compose up --build -d
   ```
   - Storefront: `http://localhost`
   - Admin Portal: `http://localhost/admin/login`
   - API Health: `http://localhost:8000/api/health`
