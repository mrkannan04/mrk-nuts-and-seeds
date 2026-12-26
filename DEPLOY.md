# Deployment Guide — Mr. K Nuts and Seeds

## Option 1: Docker Compose (Full Production Stack: PostgreSQL 16 + FastAPI + Nginx React)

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
   - Storefront: `http://localhost` (or your domain via HTTPS reverse proxy)
   - Admin Portal: `http://localhost/admin/login`
   - API Health: `http://localhost:8000/api/health`

## Option 2: Separate Cloud Deployment (Vercel Frontend + Render/Railway Backend + PostgreSQL)

1. **PostgreSQL**: Provision a PostgreSQL 16 database (Neon, Supabase, RDS, or local Postgres) and copy its connection string to `DATABASE_URL`.
2. **Backend (`backend/`)**:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Env vars: `APP_ENV=production`, `DEBUG=false`, `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS=https://your-frontend.vercel.app`, `CLOUDINARY_URL` (or `CLOUDINARY_CLOUD_NAME`/`API_KEY`/`API_SECRET`).
3. **Frontend (`frontend/`)**:
   - Build command: `npm run build`
   - Output dir: `dist`
   - Env var: `VITE_API_BASE_URL=https://your-backend-domain.com/api`
   - Add SPA fallback rewrite (`/* -> /index.html`).
