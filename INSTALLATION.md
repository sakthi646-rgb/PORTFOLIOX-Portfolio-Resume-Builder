# Installation Guide — PORTFOLIOX

## Prerequisites
- Python 3.11+ (tested on Python 3.13.15)
- MySQL Server 8.0+ (running on `127.0.0.1:3306`)
- Git & PowerShell (Windows) or Bash (Linux/macOS)

## 1. Virtual Environment & Dependencies
```powershell
cd D:\intern\portfolio_builder
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Initialize MySQL 8.0 Database
Run the non-destructive SQL script as MySQL root/admin:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\setup.sql
```
This creates `portfolio_db` (`utf8mb4`), `portfolio_user`, and grants privileges on both `portfolio_db` and `test_portfolio_db`.

## 3. Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```powershell
Copy-Item .env.example .env
```
Generate a Django `SECRET_KEY`:
```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Set `DB_PASSWORD` in `.env` to match the password configured in MySQL.

## 4. Database Migrations & Seed Data
```powershell
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo
```

## 5. Create Superuser & Run Development Server
```powershell
python manage.py createsuperuser
python manage.py runserver
```
Open `http://127.0.0.1:8000/` (admin at `http://127.0.0.1:8000/admin/`).
