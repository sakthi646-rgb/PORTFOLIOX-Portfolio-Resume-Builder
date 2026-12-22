# PROJECT REPORT: PORTFOLIOX — Portfolio Builder & Resume Generator

## 1. Abstract
**PORTFOLIOX** is a full-stack Python and Django web application backed by MySQL 8.0 (`utf8mb4`) designed to help students, software developers, and creative professionals build, customize, publish, and analyze personal portfolios while generating print-ready A4 PDF resumes from a single structured data source.

## 2. Introduction
Job seekers and students often maintain separate documents for their resume, portfolio website, and project links, leading to inconsistent updates and formatting errors. PORTFOLIOX resolves this fragmentation by storing structured career records once in a relational MySQL database and rendering them across multiple live portfolio themes and ReportLab-powered PDF resume templates.

## 3. Problem Statement
- Maintaining separate static HTML portfolios and word-processor resumes is slow and error-prone.
- Switching visual themes in static sites requires rewriting markup.
- Many resume builders lock user data behind rigid formats that break Applicant Tracking System (ATS) parsing.
- Students lack privacy-conscious analytics to understand recruiter engagement on shared portfolio links.

## 4. Objectives
1. Provide secure multi-user authentication and strict per-user data isolation.
2. Enable both an 8-step guided creation wizard and a split-screen live editor with debounced autosave.
3. Offer six genuinely distinct, responsive portfolio templates that preserve saved user data when switched.
4. Generate selectable, hyperlinked, multi-page A4 PDF resumes using ReportLab across four resume layouts.
5. Track privacy-conscious public portfolio views, unique visitors, device categories, and resume downloads with Chart.js.

## 5. Existing System vs. Proposed System
- **Existing System**: Manual static HTML/CSS coding or disconnected drag-and-drop website builders with no integrated ATS PDF resume export or structured academic/project schema.
- **Proposed System**: Centralized Django ORM + MySQL 8.0 architecture where one career profile drives both six responsive web templates and four A4 ReportLab PDF resume engines, complete with draft privacy controls and owner-excluded analytics.

## 6. System Requirements
- **Hardware**: Dual-core CPU+, 4 GB RAM+, 500 MB free disk space.
- **Software**: Python 3.11+, Django 4.2 LTS, MySQL Server 8.0, `mysqlclient`, Pillow, ReportLab, `python-dotenv`, modern web browser.

## 7. System Architecture
```text
[Browser: Bootstrap 5 / JS / Chart.js]
        │  HTTPS / CSRF-protected Requests & JSON Autosave
        ▼
[Django 4.2 Web Layer: CBVs, Forms, Auth, Public Views, JSON API]
        ├──► [Pillow Pipeline] ──► Validated & Optimized Media Files
        ├──► [ReportLab Engine] ──► A4 Unicode Selectable PDF Bytes
        └──► [Django ORM] ────────► [MySQL 8.0 (utf8mb4)]
```

## 8. Database Design & ER Diagram
The relational schema comprises 13 core tables (`auth_user` plus 12 domain tables in `builder`). Detailed table definitions and the Mermaid ER diagram are documented in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md).

## 9. Module Descriptions
1. **Authentication & Account Module (`auth_views.py`)**: Registration, login, logout, password reset flow, profile editing, and password change.
2. **Portfolio & Guided Wizard Module (`views.py`)**: Multi-portfolio CRUD, duplication, publish/draft controls, and 8-step persistent progress wizard.
3. **Live Split-Screen Editor Module (`api_views.py`, `editor.js`)**: Debounced JSON autosave, section drag-and-drop reordering, visibility toggles, Desktop/Tablet/Mobile/Fullscreen preview, and customization reset.
4. **Portfolio Template Engine (`template_catalog.py`, `portfolio_templates.css`)**: Six responsive themes with sample data gallery previews.
5. **Resume Builder & ReportLab PDF Module (`resume_generator.py`)**: Four A4 PDF templates (`ats-friendly`, `modern-professional`, `creative-resume`, `executive-resume`) with embedded TrueType `Vera` Unicode fonts and clickable URLs.
6. **Analytics & Messaging Module (`views.py`, `public_views.py`)**: Salted anonymous visitor hashing, device detection, date/granularity filters, Chart.js graphs, and honeypot-protected contact inbox.

## 10. Implementation Highlights
- **Image Safety**: Uploaded profile and project images are verified via `Pillow`, EXIF-transposed, resized proportionally (`Image.Resampling.LANCZOS`), and re-encoded safely.
- **Security**: Strict `user=request.user` ownership queries across all views and JSON APIs, `javascript:` URL scheme rejection, `DEBUG=False` hardening flags, and environment-based `.env` secrets.

## 11. Testing & Results
Comprehensive automated Django `TestCase` coverage and browser verification results are recorded in [TESTING_REPORT.md](TESTING_REPORT.md).

## 12. Limitations & Future Improvements
- **Limitations**: Analytics relies on anonymous IP+User-Agent salted hashes rather than third-party cookies; custom domain DNS mapping is not automated.
- **Future Improvements**: Custom domain CNAME support, JSON/LinkedIn import, AI-assisted bullet phrasing suggestions, and downloadable portfolio static zip export.

## 13. Conclusion
PORTFOLIOX delivers a complete, production-structured full-stack Python/Django/MySQL application combining portfolio authoring, live responsive previewing, privacy-first analytics, and automated ReportLab A4 PDF resume generation.
