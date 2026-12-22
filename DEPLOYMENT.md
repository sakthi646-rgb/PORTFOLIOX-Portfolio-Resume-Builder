# Deployment Guide — PythonAnywhere (MySQL 8.0)

This guide explains how to deploy **PORTFOLIOX** to PythonAnywhere while retaining MySQL as the primary database.

## 1. Upload Project Code
In a PythonAnywhere Bash console:
```bash
git clone <your-repo-url> ~/portfolio_builder
cd ~/portfolio_builder
```

## 2. Create Virtual Environment & Install Dependencies
```bash
mkvirtualenv --python=/usr/bin/python3.11 portfolio_venv
pip install -r requirements.txt
```

## 3. Configure PythonAnywhere MySQL Database
1. Open the **Databases** tab in PythonAnywhere.
2. Initialize MySQL and set your MySQL password.
3. Create database: `<yourusername>$portfolio_db` with `utf8mb4` encoding (e.g. `ALTER DATABASE \`<yourusername>$portfolio_db\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`).
4. Note the MySQL host: `<yourusername>.mysql.pythonanywhere-services.com`.

## 4. Create Production `.env`
Create `~/portfolio_builder/.env` with `DEBUG=False`:
```env
SECRET_KEY=<long-random-50-plus-char-secret-key>
DEBUG=False
ALLOWED_HOSTS=<yourusername>.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://<yourusername>.pythonanywhere.com
BRAND_NAME=PORTFOLIOX
TIME_ZONE=Asia/Kolkata

DB_NAME=<yourusername>$portfolio_db
DB_USER=<yourusername>
DB_PASSWORD=<your-pythonanywhere-mysql-password>
DB_HOST=<yourusername>.mysql.pythonanywhere-services.com
DB_PORT=3306

EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<your-smtp-user>
EMAIL_HOST_PASSWORD=<your-smtp-app-password>
DEFAULT_FROM_EMAIL=<your-from-email>

SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
```

## 5. Run Migrations & Collect Static Files
```bash
cd ~/portfolio_builder
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 6. Configure Web App & WSGI
1. In PythonAnywhere **Web** tab, click **Add a new web app** -> **Manual configuration** -> Python 3.11.
2. Set **Virtualenv** path to `/home/<yourusername>/.virtualenvs/portfolio_venv`.
3. Edit the WSGI configuration file using `docs/wsgi_pythonanywhere.py` as a reference.
4. Add Static files mappings in the **Web** tab:
   - URL: `/static/` -> Directory: `/home/<yourusername>/portfolio_builder/staticfiles`
   - URL: `/media/` -> Directory: `/home/<yourusername>/portfolio_builder/media`
5. Click **Reload** on the Web tab.

## 7. Troubleshooting
- **DisallowedHost**: Verify `ALLOWED_HOSTS` in `.env` matches your exact domain.
- **MySQL Access Denied / Wrong Host**: Confirm `DB_HOST` is `<yourusername>.mysql.pythonanywhere-services.com` and `DB_NAME` includes the `<yourusername>$` prefix.
- **Static CSS/JS Missing**: Ensure `collectstatic --noinput` was run and `/static/` maps to `staticfiles/`.
- **CSRF Verification Failed**: Add `https://<yourusername>.pythonanywhere.com` to `CSRF_TRUSTED_ORIGINS` in `.env`.
