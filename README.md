# Orvanta — Business Operations and Order Management Platform

A centralized web-based business operations and order management platform built with Django and PostgreSQL (Supabase). Orvanta helps small businesses (furniture makers, print shops, repair services, custom contractors) organize customers, track itemized orders, handle status workflows, and manage operations in one unified system.

---

## 📌 Project Information
- **Course**: CSIT327 – Information Management 2
- **Increment**: Project Development 4 – Deployment and Final SDD
- **Author**: Danielle D. Manguilimotan
- **Section**: IT317 - G5 / G2
- **GitHub Repository**: [https://github.com/dmanguie/Orvanta-Manguilimotan-Danielle-G2](https://github.com/dmanguie/Orvanta-Manguilimotan-Danielle-G2)
- **Live Deployment Link**: [https://orvanta-manguilimotan-danielle-g2.onrender.com](https://orvanta-manguilimotan-danielle-g2.onrender.com)

---

## 👤 Test Accounts (Per Role)

| Role | Username | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Owner** | `dmanguie` | `Password123!` | Full CRUD on customers & orders, custom order categories, revenue analytics, permanent delete |
| **Staff** | `staff_demo` | `Password123!` | Operational dashboard, create/view/edit orders, update order workflow status & remarks (cannot hard-delete) |

---

## 🚀 Implemented Features

### 1. Standard Features (Project Development 1)
- **Account Registration**: Create business owner or staff accounts with email uniqueness validation and business name branding.
- **Authentication & Password Reset**: Secure login/logout with session management, role-based dashboard redirect, and built-in password reset flow.
- **Role-Based User Dashboards**: Distinct dashboards for `Owner` and `Staff` displaying relevant metrics, order queues, and quick actions.
- **User Profile Management**: View and edit user details, business name, contact number, and profile photo.

### 2. Core Feature — Order Management (Vertical Slice, Project Development 2)
- **Customer Management (`Customer`)**:
  - Full CRUD operations for business clients with search and active/archived filtering.
  - Validation: full name + at least one contact method (email or phone) required (BR-14).
  - Archive/restore capability preserving order history integrity (BR-16).
- **Custom Order Categories (`OrderType`)**:
  - Business-defined categories tailored to industry workflows (default `General` type auto-provisioned).
- **Itemized Orders (`Order` & `OrderItem`)**:
  - Auto-generated sequential order numbers (`ORD-YYYY-NNNN`).
  - Itemized line items with automatic line total calculation ($quantity \times unit\_price$) and order total recalculation.
  - Validation: at least 1 line item required per order (BR-21); deadline & fulfillment dates must be $\ge$ order date (BR-27).
- **Order Status Tracking & Audit History (`OrderStatusHistory`)**:
  - Status workflow: `Pending` $\rightarrow$ `In Progress` $\rightarrow$ `Ready` $\rightarrow$ `Completed` / `Cancelled`.
  - Immutable audit log recording who updated the status, old status, new status, timestamp, and remarks (BR-23, BR-25).
  - Automatic `completed_at` timestamp when marked `Completed`.
- **User Data Isolation**: All customer, order, and audit records are strictly scoped to the authenticated user.

### 3. Hardening & Production Readiness (Project Development 3 & 4)
- **Custom Error Pages**: Styled `404.html`, `500.html`, and `403.html` handlers when `DEBUG=False`.
- **Atomic Transactions**: `transaction.atomic()` wrapping order creation, updates, and status transitions.
- **Production Stack**: Configured for Render with `gunicorn`, `whitenoise` static file serving (`collectstatic`), `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and HTTPS proxy security headers.

---

## 🛠️ Technology Stack
- **Backend Framework**: Django 6.1.3 (Python 3.12)
- **Database**: PostgreSQL hosted on Supabase
- **Web Server & Static Files**: Gunicorn + WhiteNoise
- **Frontend**: Django Templates, HTML5 & Responsive CSS3

---

## 💻 Local Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/dmanguie/Orvanta-Manguilimotan-Danielle-G2.git
cd Orvanta-Manguilimotan-Danielle-G2
```

### 2. Create and Activate Virtual Environment
```bash
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (`.env`)
Copy `.env.example` to `.env` and fill in your Supabase PostgreSQL credentials:
```env
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
DB_NAME=postgres
DB_USER=postgres.xxxxxxxx
DB_PASSWORD=your-supabase-db-password
DB_HOST=aws-0-ap-northeast-1.pooler.supabase.com
DB_PORT=5432
```

### 5. Apply Migrations & Run Local Server
```bash
python manage.py migrate
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## ☁️ Deployment Steps (Render + Supabase)

1. **Hosted PostgreSQL (Supabase)**:
   - Provisioned a PostgreSQL database on Supabase and retrieved the IPv4-compatible shared pooler connection parameters (`DB_HOST`, `DB_PORT=5432`, `DB_NAME=postgres`, `DB_USER`, `DB_PASSWORD`).
2. **Production Configuration (`deploy/production-settings`)**:
   - Added `gunicorn` and `whitenoise` to `requirements.txt`.
   - Configured `config/settings.py` to read `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and database credentials from environment variables, enabled `WhiteNoiseMiddleware` and `STATIC_ROOT = BASE_DIR / 'staticfiles'`, and enabled secure proxy/cookie flags when `DEBUG=False`.
   - Created `build.sh` (`pip install -r requirements.txt`, `python manage.py collectstatic --no-input`, `python manage.py migrate`) and `Procfile` (`web: gunicorn config.wsgi:application --log-file -`).
3. **Render Web Service Setup**:
   - Connected the GitHub repository (`main` branch) to a free Render Web Service.
   - Set **Build Command** to `./build.sh` and **Start Command** to `gunicorn config.wsgi:application`.
   - Configured environment variables in the Render dashboard (`DEBUG=False`, `SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
   - Verified HTTPS access, static assets, custom 404 page, and live Supabase persistence using both Owner and Staff test accounts.

---

## 🧪 Running Automated Tests

The test suite uses SQLite automatically during `manage.py test`, so no Supabase credentials are needed to run tests locally.

```bash
python manage.py test
```

Expected output: `Ran 20 tests ... OK` — covering accounts & role-based redirects, custom 404 rendering with `DEBUG=False`, customer CRUD/isolation, and order CRUD, validation, workflow history, and role restrictions.

---

## 🌿 Git Branching Strategy
- **`main`**: Production-ready, stable releases (deployed on Render). No direct commits.
- **`develop`**: Integration branch for ongoing development.
- **Work branches** (created from `develop`):
  - `feature/customer-management` – Customer CRUD and data isolation (PD2)
  - `feature/order-management` – Core feature vertical slice (PD2)
  - `hardening/access-control` – 404/500 error pages & transaction hardening (PD3)
  - `hardening/validation` – Validation and README docs (PD3)
  - `test/core-feature-tests` – Expanded test suite (PD3)
  - `fix/password-reset` – Password reset flow (PD3)
  - `deploy/production-settings` – Gunicorn, WhiteNoise, `build.sh`, `Procfile`, `render.yaml`, production settings (PD4)
  - `fix/error-pages-and-auth-ui` – Error/auth template styling & custom 404 tests (PD4)
  - `deploy/update-readme` – README deployment documentation & test accounts (PD4)
  - `deploy/final-docs` – Live Deployment Link in README & Final SDD PDF/DOCX (PD4)
