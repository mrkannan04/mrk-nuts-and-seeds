# Mr. K Nuts and Seeds

> **Pure Goodness. Naturally Better.**

Full-stack luxury e-commerce storefront and secure administrator console for nuts, seeds, sun-dried raisins, dry fruits, and single-origin dates.

## Architecture

- **Frontend (`frontend/`)**: React 18, React Router, Axios, custom botanical luxury CSS3 design system (`#FAF6EE` cream, `#FFFDF9` ivory, `#1B3B2B` forest green, `#C49A45` muted gold).
- **Backend (`backend/`)**: FastAPI, SQLAlchemy 2.0 ORM, Pydantic validation, PyJWT + bcrypt authentication, ReportLab PDF invoices, OpenPyXL Excel & CSV exports, Cloudinary image storage with local `/uploads` fallback.
- **Database**: PostgreSQL (`localhost:5432`).

## Quick Start

### 1. Start PostgreSQL & Create Database
Ensure PostgreSQL is running on `localhost:5432` and create the database:
```sql
CREATE DATABASE mister_nuts_seeds;
```
Update `backend/.env` with your PostgreSQL credentials (`DATABASE_URL`) and Cloudinary keys (`CLOUDINARY_URL` or `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`).

### 2. Run Backend (FastAPI)
```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On startup, tables are created and the initial catalog (all 14+ nuts, raisins, dry fruits, dates, seeds, and gift boxes), business settings, coupons, banners, testimonials, and initial admin user are automatically seeded.

- **Default Admin Login**: `admin@misternutsandseeds.com` / `Admin@MrK2026!` (change immediately in Business Settings after first login).

### 3. Run Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
- Customer Storefront: `http://localhost:5173`
- Admin Dashboard: `http://localhost:5173/admin/login`

### 4. Run Backend Tests
```powershell
cd backend
python tests/run_tests.py
```
