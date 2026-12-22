# Database Schema — PORTFOLIOX

- **Engine**: MySQL 8.0 (`STRICT_TRANS_TABLES`)
- **Character Set**: `utf8mb4`
- **Collation**: `utf8mb4_unicode_ci`
- **Database Name**: `portfolio_db`

## Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    AUTH_USER ||--o{ PORTFOLIO : owns
    PORTFOLIO_TEMPLATE ||--o{ PORTFOLIO : styles
    PORTFOLIO ||--o{ SKILL : has
    PORTFOLIO ||--o{ EDUCATION : has
    PORTFOLIO ||--o{ EXPERIENCE : has
    PORTFOLIO ||--o{ PROJECT : showcases
    PORTFOLIO ||--o{ CERTIFICATION : holds
    PORTFOLIO ||--o{ ACHIEVEMENT : records
    PORTFOLIO ||--o{ RESUME : generates
    PORTFOLIO ||--o{ ANALYTICS : tracks
    PORTFOLIO ||--o{ CONTACT_MESSAGE : receives
    PORTFOLIO ||--o{ PORTFOLIO_SECTION : orders
```

## Tables & Constraints

1. **`auth_user`** (Django built-in): `id`, `username` (unique), `email`, `password` (PBKDF2 hash), `first_name`, `last_name`, `is_staff`, `is_active`, `date_joined`.
2. **`builder_portfoliotemplate`**: `id`, `name`, `identifier` (unique slug), `description`, `preview_image`, `is_active`, `created_at`.
3. **`builder_portfolio`**: `id`, `user_id` (FK -> `auth_user`), `portfolio_title`, `full_name`, `professional_title`, `slug` (unique), `profile_picture`, `biography`, `email`, `phone_number`, `location`, `github_url`, `linkedin_url`, `personal_website`, `selected_template_id` (FK -> `builder_portfoliotemplate`, `SET NULL`), `primary_color`, `secondary_color`, `is_published`, `show_email_public`, `show_phone_public`, `allow_resume_download`, `show_contact_form`, `current_step`, `completed_steps` (JSON), `created_at`, `updated_at`.
   - Indexes: `(user_id, is_published)`, `(slug)`.
4. **`builder_skill`**: `id`, `portfolio_id` (FK), `name`, `category`, `proficiency` (0–100), `display_order`.
   - Unique Constraint: `unique_skill_per_portfolio (portfolio_id, name)`.
5. **`builder_education`**: `id`, `portfolio_id` (FK), `institution_name`, `degree`, `department`, `start_year`, `end_year`, `grade_or_cgpa`, `description`.
6. **`builder_experience`**: `id`, `portfolio_id` (FK), `company_name`, `job_title`, `employment_type`, `start_date`, `end_date`, `currently_working`, `description`.
7. **`builder_project`**: `id`, `portfolio_id` (FK), `title`, `description`, `image`, `technologies_used`, `github_url`, `live_demo_url`, `is_featured`, `display_order`.
8. **`builder_certification`**: `id`, `portfolio_id` (FK), `certificate_name`, `issuing_organization`, `issue_date`, `credential_url`, `certificate_file`.
9. **`builder_achievement`**: `id`, `portfolio_id` (FK), `title`, `description`, `achievement_date`.
10. **`builder_resume`**: `id`, `portfolio_id` (FK), `title`, `selected_template`, `accent_color`, `custom_summary`, `include_sections` (JSON), `created_at`, `updated_at`.
11. **`builder_analytics`**: `id`, `portfolio_id` (FK), `event_type`, `timestamp`, `visitor_id`, `device_category`.
    - Index: `(portfolio_id, event_type, timestamp)`.
12. **`builder_contactmessage`**: `id`, `portfolio_id` (FK), `sender_name`, `email`, `subject`, `message`, `created_at`, `is_read`.
13. **`builder_portfoliosection`**: `id`, `portfolio_id` (FK), `section_name`, `display_order`, `is_visible`.
    - Unique Constraint: `unique_section_per_portfolio (portfolio_id, section_name)`.
