# PORTFOLIOX — Portfolio Builder & Resume Generator

A full-stack Python, Django, and MySQL 8.0 web application that empowers students, developers, and designers to build responsive portfolios with a split-screen live editor, track privacy-conscious analytics, and export A4 PDF resumes using ReportLab.

---

## Project Overview

**PORTFOLIOX** unifies personal branding and career documentation in a single platform:
- Manage structured career data once (Personal Info, Education, Skills, Experience, Projects, Certifications, Achievements).
- Preview and publish responsive portfolios across **6 distinct visual templates** without losing saved data.
- Customize section ordering via drag-and-drop and edit live with debounced autosave.
- Generate selectable, hyperlinked **A4 PDF resumes** across **4 ReportLab resume layouts**.
- Monitor public views, unique visitors, resume downloads, and device breakdown via **Chart.js** while excluding owner previews.

---

## Key Features

- **Landing Page & Template Gallery**: Animated `PORTFOLIOX` brand logo, hero showcase, 6 live-previewable templates, resume preview, FAQ accordion, and contact form.
- **Authentication & Security**: Registration, login, logout, password reset/change, CSRF protection, strict object ownership checks, honeypot spam protection, Pillow image verification/optimization, and environment-based secrets.
- **Modern SaaS Dashboard**: Collapsible sidebar, dark/light theme toggle, real database KPIs, 14-day views chart, recent activity feed, and empty states.
- **8-Step Guided Wizard + Split-Screen Live Editor**: Step-by-step progress saved to MySQL, debounced JSON autosave, Desktop/Tablet/Mobile/Fullscreen preview modes, drag-and-drop section reordering, visibility switches, and reset customization.
- **6 Portfolio Templates**: Minimal Professional, Modern Developer, Creative Designer, Corporate Professional, Futuristic Neon, and Elegant Portfolio.
- **4 ReportLab PDF Resume Templates**: ATS Friendly, Modern Professional, Creative Resume, and Executive Resume with Unicode TrueType font embedding (`Vera`), clickable links, and automatic multi-page pagination.
- **Public Portfolio & Analytics**: Custom `/p/<slug>/` URLs, draft privacy (404 when unpublished), per-field public visibility toggles, SEO & Open Graph tags, and Chart.js analytics with 7/30/90-day and custom date filters.
- **Customized Django Admin**: Branded as `PORTFOLIOX Administration` with search, filters, pagination, and thumbnail previews.

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| Backend | Python 3.13, Django 4.2 LTS (CBVs, ORM, Auth) |
| Database | MySQL 8.0 (`mysqlclient`, `utf8mb4`) |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js |
| Media & PDF | Pillow 13, ReportLab 5 |
| Config | `python-dotenv` |

---

## Project Structure

```text
portfolio_builder/
├── builder/
│   ├── management/commands/seed_demo.py
│   ├── migrations/
│   ├── admin.py
│   ├── api_views.py
│   ├── auth_views.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── public_views.py
│   ├── resume_generator.py
│   ├── template_catalog.py
│   ├── tests.py
│   ├── urls.py
│   ├── utils.py
│   └── views.py
├── database/
│   └── setup.sql
├── docs/
│   └── wsgi_pythonanywhere.py
├── media/
├── portfolio_site/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── screenshots/
├── static/
│   ├── css/
│   │   ├── app.css
│   │   └── portfolio_templates.css
│   └── js/
│       ├── app.js
│       └── editor.js
├── templates/
│   ├── builder/
│   ├── partials/
│   ├── portfolios/
│   ├── registration/
│   └── resumes/
├── .env.example
├── .gitignore
├── DATABASE_SCHEMA.md
├── DEPLOYMENT.md
├── INSTALLATION.md
├── PROJECT_REPORT.md
├── README.md
├── TESTING_REPORT.md
├── manage.py
└── requirements.txt
```

---

## Installation & Database Configuration

See [INSTALLATION.md](INSTALLATION.md) for full step-by-step setup instructions.

Quick summary (Windows PowerShell):
```powershell
cd D:\intern\portfolio_builder
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
mysql -u root -p < database\setup.sql
copy .env.example .env
# Update SECRET_KEY and DB_PASSWORD in .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

---

## Usage Instructions

1. Open `http://127.0.0.1:8000/` in your browser.
2. Register a new account or sign in.
3. Click **Create Portfolio** to follow the 8-step guided wizard, or open **Live Editor** on an existing portfolio.
4. Add Skills, Education, Experience, Projects, Certifications, and Achievements from the sidebar.
5. Switch templates or customize colors in the split-screen editor and drag sections to reorder.
6. Toggle **Publish** to share `/p/<your-slug>/`.
7. Visit **Resume Builder** to generate and download an A4 PDF resume.

---

## Testing & Deployment

- Run automated tests: `python manage.py test -v 2` (see [TESTING_REPORT.md](TESTING_REPORT.md)).
- Deploy to PythonAnywhere with MySQL 8.0: see [DEPLOYMENT.md](DEPLOYMENT.md).

---

## Screenshots

Application screenshots captured during verification are stored in `screenshots/`:
- `01_landing_page.png` — Landing page hero & navigation
- `02_template_gallery.png` — Six portfolio templates
- `03_register_login.png` — Authentication interface
- `04_dashboard.png` — SaaS dashboard & Chart.js summary
- `05_portfolio_wizard.png` — Guided portfolio creation wizard
- `06_live_editor.png` — Split-screen live editor & section reordering
- `07_skills_projects.png` — Skill proficiency & project image management
- `08_resume_builder.png` — ReportLab resume builder & preview
- `09_public_portfolio.png` — Published public portfolio page
- `10_analytics_mobile.png` — Analytics dashboard & responsive layout

---

## Developer Information

- **Developer**: Sakthi Vel
- **Academic Background**: B.Tech Artificial Intelligence and Data Science (2024–2028), Mountzion College of Engineering and Technology
- **Project Type**: Python Full Stack Internship Project
