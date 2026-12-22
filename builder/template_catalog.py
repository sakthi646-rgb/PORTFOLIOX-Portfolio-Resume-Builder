"""
Catalog of Portfolio and Resume templates plus isolated sample data for live gallery previews.
Preserves all 6 original portfolio themes and provides the 8 Blood Black Interactive 3D templates.
"""

from datetime import date
from types import SimpleNamespace


class _SampleQuerySet(list):
    """Lightweight list wrapper exposing .all() and .exists() for ReportLab compatibility."""

    def all(self):
        return self

    def exists(self):
        return len(self) > 0


PORTFOLIO_TEMPLATES = [
    # --- 8 Blood Black Interactive 3D Portfolio Templates ---
    {
        'identifier': 'dark-magic',
        'name': 'Dark Magic',
        'category': 'Creative',
        'categories': ['3d-interactive', 'creative'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Ancient black leather magical grimoire with metallic ornaments, glowing crimson gemstone, animated page turning, embers, and interactive sections.',
        'features': ['3D Animated Book', 'Interactive Pages', 'Gemstone & Embers'],
        'model_file': 'models/arcane_book.glb',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'cosmic-orbit',
        'name': 'Cosmic Orbit',
        'category': 'Creative',
        'categories': ['3d-interactive', 'creative'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Realistic textured rotating planets with atmospheric scattering, crimson orbital rings, asteroid particles, and clickable planetary camera flight.',
        'features': ['Atmosphere Shader', 'Clickable Planets', 'Orbital Flight'],
        'model_file': '',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'neural-core',
        'name': 'Neural Core',
        'category': 'AI & Data Science',
        'categories': ['3d-interactive', 'ai-data-science', 'developer'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Black metallic 3D human head with animated neural networks, glowing crimson synapses, holographic displays, and clickable neural nodes.',
        'features': ['3D Metallic Head', 'Clickable Nodes', 'AI Visualization'],
        'model_file': 'models/neural_head.glb',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'crimson-workspace',
        'name': 'Crimson Workspace',
        'category': 'Developer',
        'categories': ['3d-interactive', 'developer', 'professional'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Interactive 3D developer room with gaming laptop, dual monitors, mechanical keyboard, wooden desk, bookshelf, coffee cup, phone, photo, and city window.',
        'features': ['6 Interactive Props', 'City Night Window', 'Camera Transitions'],
        'model_file': '',
        'preview_bg': '#020202',
        'preview_accent': '#B80000',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'liquid-blood',
        'name': 'Liquid Blood',
        'category': 'Minimal',
        'categories': ['3d-interactive', 'minimal', 'creative'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Floating glossy crimson liquid sphere over a reflective black environment with scroll-driven fluid morphing and translucent glass panels.',
        'features': ['Morphing Liquid 3D', 'Reflective Floor', 'Scroll Deformation'],
        'model_file': '',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'cyber-nexus',
        'name': 'Cyber Nexus',
        'category': 'Developer',
        'categories': ['3d-interactive', 'developer'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Futuristic holographic computer with interactive terminal, floating programming language symbols, animated circuit boards, and crimson rim lighting.',
        'features': ['Holographic PC', 'Circuit Boards', 'Terminal Intro'],
        'model_file': 'models/cyber_workstation.glb',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'minimal-luxury',
        'name': 'Minimal Luxury',
        'category': 'Professional',
        'categories': ['3d-interactive', 'professional', 'minimal'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Realistic brushed metallic sculpture over veined black marble with reflective surfaces, studio lighting, and refined editorial typography.',
        'features': ['Metallic Sculpture', 'Black Marble', 'Studio Lighting'],
        'model_file': 'models/royal_monolith.glb',
        'preview_bg': '#020202',
        'preview_accent': '#B80000',
        'default_primary': '#780000',
        'default_secondary': '#FF1525',
    },
    {
        'identifier': 'phantom-gallery',
        'name': 'Phantom Gallery',
        'category': 'Creative',
        'categories': ['3d-interactive', 'creative'],
        'is_3d': True,
        'is_interactive': True,
        'badge': 'Interactive 3D',
        'description': 'Virtual architectural exhibition with floating photography frames, dynamic crimson spotlights, reflective flooring, walkthrough nav, and lightbox.',
        'features': ['Virtual Exhibition', 'Dynamic Spotlights', 'Fullscreen Viewer'],
        'model_file': '',
        'preview_bg': '#020202',
        'preview_accent': '#FF1525',
        'default_primary': '#B80000',
        'default_secondary': '#FF1525',
    },

    # --- 6 Original Portfolio Templates (Preserved) ---
    {
        'identifier': 'minimal-professional',
        'name': 'Minimal Professional',
        'category': 'Minimal',
        'categories': ['minimal', 'professional'],
        'is_3d': False,
        'is_interactive': False,
        'badge': 'Classic',
        'description': 'Clean white canvas, crisp editorial spacing, and focused typography ideal for software engineers and analysts.',
        'features': ['Editorial Grid', 'High Readability', 'ATS Aligned'],
        'model_file': '',
        'preview_bg': '#FFFFFF',
        'preview_accent': '#2563EB',
        'default_primary': '#2563EB',
        'default_secondary': '#0F172A',
    },
    {
        'identifier': 'modern-developer',
        'name': 'Modern Developer',
        'category': 'Developer',
        'categories': ['developer'],
        'is_3d': False,
        'is_interactive': True,
        'badge': 'Developer',
        'description': 'Dark code-inspired aesthetic with terminal badges, monospace accents, and interactive project showcase cards.',
        'features': ['Terminal Accents', 'Monospace UI', 'Dark Theme'],
        'model_file': '',
        'preview_bg': '#0B1120',
        'preview_accent': '#06B6D4',
        'default_primary': '#06B6D4',
        'default_secondary': '#7C3AED',
    },
    {
        'identifier': 'creative-designer',
        'name': 'Creative Designer',
        'category': 'Creative',
        'categories': ['creative'],
        'is_3d': False,
        'is_interactive': False,
        'badge': 'Creative',
        'description': 'Bold expressive headings, vibrant visual project gallery, and structured card depth for creatives.',
        'features': ['Bold Framing', 'Project Gallery', 'Expressive'],
        'model_file': '',
        'preview_bg': '#FAF5FF',
        'preview_accent': '#EC4899',
        'default_primary': '#7C3AED',
        'default_secondary': '#EC4899',
    },
    {
        'identifier': 'corporate-professional',
        'name': 'Corporate Professional',
        'category': 'Professional',
        'categories': ['professional'],
        'is_3d': False,
        'is_interactive': False,
        'badge': 'Professional',
        'description': 'Structured navy and crisp white layout featuring a clear executive summary and chronological timeline.',
        'features': ['Executive Banner', 'Structured Timeline', 'Print Ready'],
        'model_file': '',
        'preview_bg': '#F8FAFC',
        'preview_accent': '#1E3A8A',
        'default_primary': '#1E3A8A',
        'default_secondary': '#0284C7',
    },
    {
        'identifier': 'futuristic-neon',
        'name': 'Futuristic Neon',
        'category': 'Developer',
        'categories': ['developer', 'creative'],
        'is_3d': False,
        'is_interactive': True,
        'badge': 'Modern Dark',
        'description': 'Sleek obsidian glassmorphism with sharp highlights and HUD-inspired section framing.',
        'features': ['Glass Cards', 'HUD Framing', 'Modern Dark'],
        'model_file': '',
        'preview_bg': '#09090F',
        'preview_accent': '#7C3AED',
        'default_primary': '#7C3AED',
        'default_secondary': '#06B6D4',
    },
    {
        'identifier': 'elegant-portfolio',
        'name': 'Elegant Portfolio',
        'category': 'Minimal',
        'categories': ['minimal', 'professional'],
        'is_3d': False,
        'is_interactive': False,
        'badge': 'Editorial',
        'description': 'Refined editorial serif headings, warm ivory surface, and generous whitespace for standout storytelling.',
        'features': ['Serif Headings', 'Ivory Canvas', 'Minimalist'],
        'model_file': '',
        'preview_bg': '#FCFBF7',
        'preview_accent': '#92400E',
        'default_primary': '#92400E',
        'default_secondary': '#1C1917',
    },
]

RESUME_TEMPLATES = [
    {
        'identifier': 'ats-friendly',
        'name': 'ATS Friendly',
        'description': 'Single-column, machine-readable white A4 layout optimized for Applicant Tracking Systems and technical recruiters.',
        'recommended': True,
    },
    {
        'identifier': 'modern-professional',
        'name': 'Modern Professional',
        'description': 'Clean two-zone visual hierarchy with accent divider bars and structured skill badges.',
        'recommended': False,
    },
    {
        'identifier': 'creative-resume',
        'name': 'Creative Resume',
        'description': 'Distinctive header banner and modern card-like section callouts tailored for designers and product builders.',
        'recommended': False,
    },
    {
        'identifier': 'executive-resume',
        'name': 'Executive Resume',
        'description': 'Classic high-impact layout emphasizing leadership summary, milestones, and measurable outcomes.',
        'recommended': False,
    },
]


def ensure_default_templates():
    """Idempotently ensure all 14 active templates exist in MySQL without deleting legacy rows."""
    from .models import PortfolioTemplate

    active_ids = [t['identifier'] for t in PORTFOLIO_TEMPLATES]
    PortfolioTemplate.objects.exclude(identifier__in=active_ids).update(is_active=False)

    created_or_existing = []
    for item in PORTFOLIO_TEMPLATES:
        obj, created = PortfolioTemplate.objects.get_or_create(
            identifier=item['identifier'],
            defaults={
                'name': item['name'],
                'description': item['description'],
                'is_active': True,
            },
        )
        if not created and (obj.name != item['name'] or obj.description != item['description'] or not obj.is_active):
            obj.name = item['name']
            obj.description = item['description']
            obj.is_active = True
            obj.save(update_fields=['name', 'description', 'is_active'])
        created_or_existing.append(obj)
    return created_or_existing


def get_template_meta(identifier: str) -> dict:
    for item in PORTFOLIO_TEMPLATES:
        if item['identifier'] == identifier:
            return item
    return PORTFOLIO_TEMPLATES[0]


def get_adjacent_templates(identifier: str):
    ids = [t['identifier'] for t in PORTFOLIO_TEMPLATES]
    if identifier not in ids:
        return PORTFOLIO_TEMPLATES[-1], PORTFOLIO_TEMPLATES[1]
    idx = ids.index(identifier)
    prev_tpl = PORTFOLIO_TEMPLATES[(idx - 1) % len(PORTFOLIO_TEMPLATES)]
    next_tpl = PORTFOLIO_TEMPLATES[(idx + 1) % len(PORTFOLIO_TEMPLATES)]
    return prev_tpl, next_tpl


def build_sample_portfolio_context(template_identifier: str):
    """
    Build isolated sample portfolio data for Live Template Previews.
    Strictly separate from real user MySQL records; avoids inventing personal contact details or credentials.
    """
    meta = get_template_meta(template_identifier)

    skills = _SampleQuerySet([
        SimpleNamespace(name='Python', category='Programming Languages', proficiency=92),
        SimpleNamespace(name='Java', category='Programming Languages', proficiency=84),
        SimpleNamespace(name='React.js', category='Frontend Development', proficiency=85),
        SimpleNamespace(name='SQL', category='Database', proficiency=86),
        SimpleNamespace(name='Django', category='Backend Development', proficiency=90),
        SimpleNamespace(name='Machine Learning', category='Artificial Intelligence', proficiency=82),
    ])

    educations = _SampleQuerySet([
        SimpleNamespace(
            institution_name='Mountzion College of Engineering and Technology',
            degree='B.Tech Artificial Intelligence and Data Science',
            department='Artificial Intelligence and Data Science',
            start_year=2024,
            end_year=2028,
            grade_or_cgpa='',
            description='Undergraduate engineering focus on full-stack web architecture, relational databases, and applied machine learning.',
        )
    ])

    experiences = _SampleQuerySet([
        SimpleNamespace(
            company_name='Mountzion College of Engineering and Technology — Student Lab',
            job_title='Student Full-Stack & AI Project Developer',
            employment_type='Academic Sample',
            start_date=date(2024, 6, 1),
            end_date=None,
            currently_working=True,
            description='Sample preview entry illustrating how academic lab projects, internships, or open-source roles appear in this template.',
        )
    ])

    projects = _SampleQuerySet([
        SimpleNamespace(
            title='College Lab Asset Management System',
            description='Structured laboratory inventory and maintenance tracking platform designed to log equipment availability, lab allocations, and inspection records.',
            image=None,
            technologies_used='Python, Django, SQL, Bootstrap',
            tech_list=['Python', 'Django', 'SQL', 'Bootstrap'],
            github_url='',
            live_demo_url='',
            is_featured=True,
        ),
        SimpleNamespace(
            title='TECHZONE Electronics Catalog',
            description='Full-stack electronics product catalog featuring dynamic category filtering, specification comparison cards, and relational inventory management.',
            image=None,
            technologies_used='Python, Django, SQL, React.js',
            tech_list=['Python', 'Django', 'SQL', 'React.js'],
            github_url='',
            live_demo_url='',
            is_featured=True,
        ),
        SimpleNamespace(
            title='PORTFOLIOX Portfolio Builder',
            description='Interactive portfolio builder and A4 PDF resume studio powered by Django, MySQL, Three.js 3D scenes, GSAP animations, and ReportLab.',
            image=None,
            technologies_used='Django, MySQL, Three.js, GSAP',
            tech_list=['Django', 'MySQL', 'Three.js', 'GSAP'],
            github_url='',
            live_demo_url='',
            is_featured=True,
        ),
        SimpleNamespace(
            title='AI Sentiment Analysis System',
            description='Natural language processing pipeline classifying text polarity with Python machine learning models and an interactive web dashboard.',
            image=None,
            technologies_used='Python, Machine Learning, React.js, SQL',
            tech_list=['Python', 'Machine Learning', 'React.js', 'SQL'],
            github_url='',
            live_demo_url='',
            is_featured=False,
        ),
    ])

    certifications = _SampleQuerySet([
        SimpleNamespace(
            certificate_name='Sample Certification Slot (Add Your Verified Certificates)',
            issuing_organization='Sample Preview Placeholder',
            issue_date=None,
            credential_url='',
            certificate_file=None,
        )
    ])

    achievements = _SampleQuerySet([
        SimpleNamespace(
            title='Sample Achievement Slot (Add Your Hackathons & Awards)',
            description='Preview placeholder demonstrating how academic awards, coding milestones, and competitions render in this theme.',
            achievement_date=None,
        )
    ])

    sections = [
        SimpleNamespace(section_name=name, is_visible=True, display_order=idx)
        for idx, name in enumerate(
            ['about', 'skills', 'experience', 'projects', 'education', 'certifications', 'achievements', 'contact'],
            start=1,
        )
    ]

    sample_portfolio = SimpleNamespace(
        id=0,
        portfolio_title='Sakthi — Student Developer Portfolio (Sample)',
        full_name='Sakthi',
        professional_title='Student Developer · B.Tech Artificial Intelligence and Data Science',
        slug='sample-preview',
        profile_picture=None,
        biography=(
            'Student Developer pursuing B.Tech Artificial Intelligence and Data Science (2024–2028) at '
            'Mountzion College of Engineering and Technology. Focused on full-stack software engineering with '
            'Python, Java, React.js, SQL, Django, and applied Machine Learning.'
        ),
        email='',
        phone_number='',
        location='Mountzion College of Engineering and Technology (2024–2028)',
        github_url='',
        linkedin_url='',
        personal_website='',
        primary_color=meta['default_primary'],
        secondary_color=meta['default_secondary'],
        is_published=True,
        show_email_public=False,
        show_phone_public=False,
        allow_resume_download=True,
        show_contact_form=True,
        get_template_identifier=lambda: template_identifier,
        skills=skills,
        educations=educations,
        experiences=experiences,
        projects=projects,
        certifications=certifications,
        achievements=achievements,
    )

    return {
        'portfolio': sample_portfolio,
        'template_id': template_identifier,
        'template_meta': meta,
        'skills': skills,
        'educations': educations,
        'experiences': experiences,
        'projects': projects,
        'certifications': certifications,
        'achievements': achievements,
        'sections': sections,
        'is_preview': True,
        'is_sample_preview': True,
    }


def build_sample_resume_object(template_identifier: str):
    """Build an in-memory Resume-compatible object for sample PDF downloads."""
    ctx = build_sample_portfolio_context(template_identifier)
    portfolio = ctx['portfolio']
    return SimpleNamespace(
        portfolio=portfolio,
        title=f'{portfolio.full_name} — Sample Resume',
        selected_template='ats-friendly',
        accent_color='#1E293B',
        custom_summary=portfolio.biography,
        get_included_sections=lambda: {
            'summary': True,
            'skills': True,
            'experience': True,
            'projects': True,
            'education': True,
            'certifications': False,
            'achievements': False,
        },
    )
