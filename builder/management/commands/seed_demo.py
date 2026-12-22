from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from builder.models import (
    Achievement,
    Analytics,
    Certification,
    ContactMessage,
    Education,
    Experience,
    Portfolio,
    PortfolioTemplate,
    Project,
    Resume,
    Skill,
)
from builder.template_catalog import ensure_default_templates


class Command(BaseCommand):
    help = 'Seed idempotent realistic demo data and optional private student example portfolio.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-example',
            action='store_true',
            help='Skip creating the private Sakthi Vel example portfolio.',
        )

    def handle(self, *args, **options):
        ensure_default_templates()
        futuristic = PortfolioTemplate.objects.filter(identifier='futuristic-neon').first()
        minimal = PortfolioTemplate.objects.filter(identifier='minimal-professional').first()

        # 1. Fictional Demo User (Public showcase)
        demo_user, created = User.objects.get_or_create(
            username='demo_user',
            defaults={
                'email': 'demo@portfoliox.example',
                'first_name': 'Aarav',
                'last_name': 'Nair',
            },
        )
        if created:
            demo_user.set_password('DemoPass@2026')
            demo_user.save()

        demo_portfolio, _ = Portfolio.objects.get_or_create(
            slug='aarav-nair-demo',
            defaults={
                'user': demo_user,
                'portfolio_title': 'Aarav Nair — Full-Stack Engineering',
                'full_name': 'Aarav Nair',
                'professional_title': 'Full-Stack Python & Django Developer',
                'biography': (
                    'Software engineer focused on reliable Django web platforms, MySQL query tuning, '
                    'and clean responsive frontends.'
                ),
                'email': 'aarav.nair@portfoliox.example',
                'location': 'Bengaluru, India',
                'github_url': 'https://github.com/example',
                'linkedin_url': 'https://linkedin.com/in/example',
                'selected_template': futuristic,
                'primary_color': '#7C3AED',
                'secondary_color': '#06B6D4',
                'is_published': True,
                'show_email_public': True,
                'show_phone_public': False,
                'allow_resume_download': True,
                'show_contact_form': True,
                'current_step': 8,
                'completed_steps': [1, 2, 3, 4, 5, 6, 7, 8],
            },
        )

        demo_skills = [
            ('Python', 'Programming Languages', 92, 1),
            ('Django', 'Backend Development', 90, 2),
            ('MySQL', 'Database', 85, 3),
            ('Bootstrap 5', 'Frontend Development', 88, 4),
            ('JavaScript', 'Frontend Development', 84, 5),
        ]
        for name, category, prof, order in demo_skills:
            Skill.objects.get_or_create(
                portfolio=demo_portfolio,
                name=name,
                defaults={'category': category, 'proficiency': prof, 'display_order': order},
            )

        Education.objects.get_or_create(
            portfolio=demo_portfolio,
            institution_name='National Institute of Technology Demo',
            degree='B.E. Computer Science',
            defaults={
                'department': 'Computer Science & Engineering',
                'start_year': 2021,
                'end_year': 2025,
                'grade_or_cgpa': '8.8 CGPA',
            },
        )

        Experience.objects.get_or_create(
            portfolio=demo_portfolio,
            company_name='CloudScale Systems',
            job_title='Backend Engineering Intern',
            defaults={
                'employment_type': 'Internship',
                'start_date': date(2024, 5, 1),
                'end_date': date(2024, 8, 31),
                'currently_working': False,
                'description': 'Developed Django APIs, optimized MySQL indexes, and built automated PDF exports.',
            },
        )

        demo_projects = [
            (
                'FinPulse Analytics',
                'Personal finance tracker with Chart.js visualizations and automated budget insights.',
                'Python, Django, MySQL, Chart.js',
                True,
                1,
            ),
            (
                'DocuFlow PDF Studio',
                'A4 document automation service generating selectable, hyperlinked ReportLab PDFs.',
                'Python, ReportLab, Bootstrap 5',
                True,
                2,
            ),
        ]
        for title, desc, tech, featured, order in demo_projects:
            Project.objects.get_or_create(
                portfolio=demo_portfolio,
                title=title,
                defaults={
                    'description': desc,
                    'technologies_used': tech,
                    'github_url': 'https://github.com/example',
                    'is_featured': featured,
                    'display_order': order,
                },
            )

        Certification.objects.get_or_create(
            portfolio=demo_portfolio,
            certificate_name='Full-Stack Python Web Engineering',
            issuing_organization='OpenDev Academy',
            defaults={'issue_date': date(2025, 1, 15)},
        )

        Achievement.objects.get_or_create(
            portfolio=demo_portfolio,
            title='Smart Campus Hackathon Finalist',
            defaults={
                'description': 'Built a real-time lab equipment tracker within 24 hours.',
                'achievement_date': date(2024, 11, 10),
            },
        )

        Resume.objects.get_or_create(
            portfolio=demo_portfolio,
            title='Aarav Nair — ATS Resume',
            defaults={'selected_template': 'ats-friendly', 'accent_color': '#1E293B'},
        )

        if not Analytics.objects.filter(portfolio=demo_portfolio).exists():
            now = timezone.now()
            sample_events = []
            for days_ago, device, vid in [
                (6, 'desktop', 'demo-v1'),
                (5, 'mobile', 'demo-v2'),
                (4, 'desktop', 'demo-v1'),
                (3, 'tablet', 'demo-v3'),
                (2, 'desktop', 'demo-v4'),
                (1, 'mobile', 'demo-v5'),
                (0, 'desktop', 'demo-v6'),
            ]:
                ev = Analytics.objects.create(
                    portfolio=demo_portfolio,
                    event_type='view',
                    visitor_id=vid,
                    device_category=device,
                )
                Analytics.objects.filter(pk=ev.pk).update(timestamp=now - timedelta(days=days_ago))
                sample_events.append(ev)
            Analytics.objects.create(
                portfolio=demo_portfolio,
                event_type='resume_download',
                visitor_id='demo-v4',
                device_category='desktop',
            )

        ContactMessage.objects.get_or_create(
            portfolio=demo_portfolio,
            sender_name='Recruiter Demo',
            email='recruiter@example.com',
            subject='Backend Internship Opportunity',
            defaults={'message': 'Hello Aarav, we enjoyed reviewing your Django projects and would like to connect.'},
        )

        # 2. Private Example Portfolio for Sakthi Vel (strictly no invented contact/work/awards/certs)
        if not options['skip_example']:
            sakthi_user, s_created = User.objects.get_or_create(
                username='sakthi_vel',
                defaults={
                    'email': '',
                    'first_name': 'Sakthi',
                    'last_name': 'Vel',
                },
            )
            if s_created:
                sakthi_user.set_password('SakthiExample@2026')
                sakthi_user.save()

            sakthi_portfolio, _ = Portfolio.objects.get_or_create(
                slug='sakthi-vel-example',
                defaults={
                    'user': sakthi_user,
                    'portfolio_title': 'Sakthi Vel — Student Developer Portfolio',
                    'full_name': 'Sakthi Vel',
                    'professional_title': 'Student Developer',
                    'biography': (
                        'Undergraduate student pursuing B.Tech in Artificial Intelligence and Data Science '
                        'with a focus on full-stack web applications using Python, Django, React.js, Java, and SQL.'
                    ),
                    'selected_template': minimal,
                    'primary_color': '#2563EB',
                    'secondary_color': '#06B6D4',
                    'is_published': False,  # Private by default
                    'show_email_public': False,
                    'show_phone_public': False,
                    'allow_resume_download': False,
                    'show_contact_form': False,
                    'current_step': 5,
                    'completed_steps': [1, 2, 3, 5],
                },
            )

            Education.objects.get_or_create(
                portfolio=sakthi_portfolio,
                institution_name='Mountzion College of Engineering and Technology',
                degree='B.Tech Artificial Intelligence and Data Science',
                defaults={
                    'department': 'Artificial Intelligence and Data Science',
                    'start_year': 2024,
                    'end_year': 2028,
                },
            )

            sakthi_skills = [
                ('Python', 'Programming Languages', 85, 1),
                ('Java', 'Programming Languages', 80, 2),
                ('React.js', 'Frontend Development', 80, 3),
                ('SQL', 'Database', 82, 4),
                ('Django', 'Backend Development', 85, 5),
            ]
            for name, category, prof, order in sakthi_skills:
                Skill.objects.get_or_create(
                    portfolio=sakthi_portfolio,
                    name=name,
                    defaults={'category': category, 'proficiency': prof, 'display_order': order},
                )

            sakthi_projects = [
                (
                    'TECHZONE Electronics Product Catalog',
                    'Full-stack electronics product catalog web application with category filtering and database management.',
                    'Python, Django, MySQL, Bootstrap',
                    True,
                    1,
                ),
                (
                    'College Lab Asset Management',
                    'Structured academic asset tracking tool for laboratory equipment inventory and maintenance logs.',
                    'Python, SQL, Django',
                    False,
                    2,
                ),
                (
                    'Portfolio Builder',
                    'Full-stack portfolio builder and ReportLab A4 resume generator built with Django and MySQL 8.0.',
                    'Python, Django, MySQL, ReportLab, Chart.js',
                    True,
                    3,
                ),
            ]
            for title, desc, tech, featured, order in sakthi_projects:
                Project.objects.get_or_create(
                    portfolio=sakthi_portfolio,
                    title=title,
                    defaults={
                        'description': desc,
                        'technologies_used': tech,
                        'is_featured': featured,
                        'display_order': order,
                    },
                )

        self.stdout.write(self.style.SUCCESS('Successfully seeded demo and private example data (idempotent).'))
