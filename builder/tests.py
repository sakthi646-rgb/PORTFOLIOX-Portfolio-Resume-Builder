import io
import json
from datetime import date

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from builder.models import (
    Achievement,
    Analytics,
    Certification,
    ContactMessage,
    Education,
    Experience,
    Portfolio,
    PortfolioSection,
    PortfolioTemplate,
    Project,
    Resume,
    Skill,
    TemplateFavorite,
)
from builder.resume_generator import generate_resume_pdf_bytes
from builder.template_catalog import PORTFOLIO_TEMPLATES, ensure_default_templates


def _make_test_image(name='sample.png', size=(300, 150), color=(124, 58, 237)):
    buf = io.BytesIO()
    img = Image.new('RGB', size, color)
    img.save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


class PortfolioBuilderTestSuite(TestCase):
    def setUp(self):
        ensure_default_templates()
        self.user_a = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        self.user_b = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='StrongPassword123!',
        )
        self.tpl_minimal = PortfolioTemplate.objects.get(identifier='minimal-professional')
        self.tpl_neon = PortfolioTemplate.objects.get(identifier='futuristic-neon')
        self.portfolio_a = Portfolio.objects.create(
            user=self.user_a,
            portfolio_title='Alice Engineering Portfolio',
            full_name='Alice Developer',
            professional_title='Backend Engineer',
            slug='alice-dev',
            email='alice@example.com',
            biography='Python and Django builder.',
            selected_template=self.tpl_minimal,
            is_published=False,
        )

    def test_user_registration_login_logout(self):
        res = self.client.post(
            reverse('builder:register'),
            {
                'username': 'charlie',
                'first_name': 'Charlie',
                'last_name': 'Tester',
                'email': 'charlie@example.com',
                'password1': 'ComplexPass987!',
                'password2': 'ComplexPass987!',
            },
        )
        self.assertRedirects(res, reverse('builder:dashboard'))
        self.assertTrue(User.objects.filter(username='charlie').exists())

        res_logout = self.client.post(reverse('builder:logout'))
        self.assertRedirects(res_logout, reverse('builder:landing'))

        res_login = self.client.post(
            reverse('builder:login'),
            {'username': 'charlie', 'password': 'ComplexPass987!'},
        )
        self.assertRedirects(res_login, reverse('builder:dashboard'))

    def test_unauthorized_access_redirects_to_login(self):
        for name, kwargs in [
            ('builder:dashboard', {}),
            ('builder:portfolio_list', {}),
            ('builder:portfolio_create', {}),
            ('builder:portfolio_editor', {'pk': self.portfolio_a.pk}),
            ('builder:resume_list', {}),
            ('builder:analytics_dashboard', {}),
            ('builder:message_list', {}),
        ]:
            res = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(res.status_code, 302)
            self.assertIn('/login/', res.url)

    def test_portfolio_crud_and_duplication(self):
        self.client.force_login(self.user_a)
        res = self.client.post(
            reverse('builder:portfolio_create'),
            {
                'portfolio_title': 'Alice AI Showcase',
                'full_name': 'Alice Developer',
                'professional_title': 'ML Engineer',
                'biography': 'Building AI pipelines.',
                'email': 'alice@example.com',
            },
        )
        self.assertEqual(res.status_code, 302)
        created = Portfolio.objects.get(portfolio_title='Alice AI Showcase')
        self.assertEqual(created.sections.count(), 8)

        # Add child records, then duplicate
        Skill.objects.create(portfolio=created, name='Python', category='Programming Languages', proficiency=95)
        Project.objects.create(portfolio=created, title='ML Engine', description='Inference server')
        dup_res = self.client.post(reverse('builder:portfolio_duplicate', kwargs={'pk': created.pk}))
        self.assertRedirects(dup_res, reverse('builder:portfolio_list'))

        dup = Portfolio.objects.get(portfolio_title='Alice AI Showcase (Copy)')
        self.assertFalse(dup.is_published)
        self.assertEqual(dup.skills.count(), 1)
        self.assertEqual(dup.projects.count(), 1)

        # Delete
        del_res = self.client.post(reverse('builder:portfolio_delete', kwargs={'pk': dup.pk}))
        self.assertRedirects(del_res, reverse('builder:portfolio_list'))
        self.assertFalse(Portfolio.objects.filter(pk=dup.pk).exists())

    def test_live_editor_autosave_template_switch_and_section_ordering(self):
        self.client.force_login(self.user_a)
        Skill.objects.create(portfolio=self.portfolio_a, name='Django', category='Backend Development', proficiency=90)

        # Autosave changes & switch template
        res = self.client.post(
            reverse('builder:api_portfolio_autosave', kwargs={'pk': self.portfolio_a.pk}),
            data=json.dumps({
                'portfolio_title': 'Alice Updated Portfolio',
                'full_name': 'Alice Developer',
                'selected_template': 'futuristic-neon',
                'primary_color': '#06B6D4',
                'is_published': True,
            }),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        self.portfolio_a.refresh_from_db()
        self.assertEqual(self.portfolio_a.portfolio_title, 'Alice Updated Portfolio')
        self.assertEqual(self.portfolio_a.selected_template.identifier, 'futuristic-neon')
        self.assertTrue(self.portfolio_a.is_published)
        # Verify switching template preserved existing skill data
        self.assertEqual(self.portfolio_a.skills.count(), 1)

        # Section ordering & visibility
        reorder_res = self.client.post(
            reverse('builder:api_sections_reorder', kwargs={'pk': self.portfolio_a.pk}),
            data=json.dumps({
                'sections': [
                    {'section_name': 'projects', 'is_visible': True},
                    {'section_name': 'skills', 'is_visible': False},
                ]
            }),
            content_type='application/json',
        )
        self.assertEqual(reorder_res.status_code, 200)
        proj_sec = PortfolioSection.objects.get(portfolio=self.portfolio_a, section_name='projects')
        skill_sec = PortfolioSection.objects.get(portfolio=self.portfolio_a, section_name='skills')
        self.assertEqual(proj_sec.display_order, 1)
        self.assertFalse(skill_sec.is_visible)

    def test_skill_education_experience_project_crud_and_validation(self):
        self.client.force_login(self.user_a)

        # Skill create + duplicate rejection
        self.client.post(
            f"{reverse('builder:skill_manage')}?portfolio={self.portfolio_a.pk}",
            {'portfolio_id': self.portfolio_a.pk, 'name': 'Python', 'category': 'Programming Languages', 'proficiency': 90, 'display_order': 1},
        )
        self.assertEqual(self.portfolio_a.skills.filter(name='Python').count(), 1)

        dup_skill_res = self.client.post(
            f"{reverse('builder:skill_manage')}?portfolio={self.portfolio_a.pk}",
            {'portfolio_id': self.portfolio_a.pk, 'name': 'python', 'category': 'Programming Languages', 'proficiency': 85, 'display_order': 2},
        )
        self.assertEqual(dup_skill_res.status_code, 200)
        self.assertEqual(self.portfolio_a.skills.count(), 1)

        # Education create + invalid year validation
        bad_edu = Education(
            portfolio=self.portfolio_a,
            institution_name='Tech Univ',
            degree='B.Tech',
            start_year=2025,
            end_year=2022,
        )
        with self.assertRaises(ValidationError):
            bad_edu.full_clean()

        self.client.post(
            f"{reverse('builder:education_manage')}?portfolio={self.portfolio_a.pk}",
            {'portfolio_id': self.portfolio_a.pk, 'institution_name': 'Tech Univ', 'degree': 'B.Tech', 'start_year': 2021, 'end_year': 2025},
        )
        self.assertEqual(self.portfolio_a.educations.count(), 1)

        # Experience invalid dates
        bad_exp = Experience(
            portfolio=self.portfolio_a,
            company_name='Acme',
            job_title='Dev',
            start_date=date(2025, 6, 1),
            end_date=date(2024, 6, 1),
            currently_working=False,
        )
        with self.assertRaises(ValidationError):
            bad_exp.full_clean()

        self.client.post(
            f"{reverse('builder:experience_manage')}?portfolio={self.portfolio_a.pk}",
            {
                'portfolio_id': self.portfolio_a.pk,
                'company_name': 'Acme Labs',
                'job_title': 'Python Intern',
                'employment_type': 'Internship',
                'start_date': '2024-05-01',
                'end_date': '2024-08-01',
                'currently_working': False,
            },
        )
        self.assertEqual(self.portfolio_a.experiences.count(), 1)

        # Project upload with Pillow aspect ratio preservation
        img_file = _make_test_image(size=(400, 200))
        self.client.post(
            f"{reverse('builder:project_manage')}?portfolio={self.portfolio_a.pk}",
            {
                'portfolio_id': self.portfolio_a.pk,
                'title': 'Catalog App',
                'description': 'Full-stack product catalog.',
                'image': img_file,
                'technologies_used': 'Django, MySQL',
                'github_url': 'https://github.com/example/catalog',
                'is_featured': True,
                'display_order': 1,
            },
        )
        proj = self.portfolio_a.projects.get(title='Catalog App')
        self.assertTrue(bool(proj.image))
        with Image.open(proj.image.path) as saved_img:
            self.assertEqual(saved_img.width, saved_img.height * 2)

        # Reject unsafe javascript: URL
        bad_portfolio = Portfolio(
            user=self.user_a,
            portfolio_title='Bad URL',
            full_name='Alice',
            github_url='javascript:alert(1)',
        )
        with self.assertRaises(ValidationError):
            bad_portfolio.full_clean()

    def test_private_portfolio_protection_and_public_analytics_and_contact(self):
        # Draft portfolio must return 404 on public URL
        public_url = reverse('builder:public_portfolio', kwargs={'slug': self.portfolio_a.slug})
        res_draft = self.client.get(public_url)
        self.assertEqual(res_draft.status_code, 404)

        # Publish portfolio
        self.portfolio_a.is_published = True
        self.portfolio_a.save()

        # Owner preview on public URL must NOT record analytics
        self.client.force_login(self.user_a)
        res_owner = self.client.get(public_url)
        self.assertEqual(res_owner.status_code, 200)
        self.assertEqual(Analytics.objects.filter(portfolio=self.portfolio_a).count(), 0)

        # Anonymous visitor view MUST record analytics
        self.client.logout()
        res_anon = self.client.get(public_url, HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile')
        self.assertEqual(res_anon.status_code, 200)
        view_ev = Analytics.objects.get(portfolio=self.portfolio_a, event_type='view')
        self.assertEqual(view_ev.device_category, 'mobile')

        # Contact message submission
        msg_res = self.client.post(
            public_url,
            {
                'sender_name': 'Hiring Manager',
                'email': 'hr@company.com',
                'subject': 'Interview Invite',
                'message': 'Would love to chat about a backend role.',
                'website_hp': '',
            },
        )
        self.assertRedirects(msg_res, public_url)
        self.assertEqual(ContactMessage.objects.filter(portfolio=self.portfolio_a).count(), 1)

        # Honeypot spam check
        spam_res = self.client.post(
            public_url,
            {
                'sender_name': 'Bot',
                'email': 'bot@spam.com',
                'subject': 'Spam',
                'message': 'Buy now',
                'website_hp': 'http://spam.invalid',
            },
        )
        self.assertEqual(spam_res.status_code, 200)
        self.assertEqual(ContactMessage.objects.filter(portfolio=self.portfolio_a).count(), 1)

    def test_resume_pdf_generation_and_download_all_templates(self):
        Skill.objects.create(portfolio=self.portfolio_a, name='Python', proficiency=95)
        Education.objects.create(portfolio=self.portfolio_a, institution_name='MIT Demo', degree='B.Tech', start_year=2021, end_year=2025)
        Experience.objects.create(portfolio=self.portfolio_a, company_name='Lab', job_title='Intern', start_date=date(2024, 1, 1), currently_working=True)
        Project.objects.create(portfolio=self.portfolio_a, title='Resume Engine', description='Long description ' * 25, technologies_used='Python, ReportLab')
        Certification.objects.create(portfolio=self.portfolio_a, certificate_name='Django Cert', issuing_organization='PSF')
        Achievement.objects.create(portfolio=self.portfolio_a, title='Hackathon Winner')

        for tpl_key, _ in Resume.TEMPLATE_CHOICES:
            resume = Resume.objects.create(
                portfolio=self.portfolio_a,
                title=f'Resume {tpl_key}',
                selected_template=tpl_key,
            )
            pdf_bytes = generate_resume_pdf_bytes(resume)
            self.assertTrue(pdf_bytes.startswith(b'%PDF'))
            self.assertGreater(len(pdf_bytes), 1500)

        # Owner download
        self.client.force_login(self.user_a)
        r = self.portfolio_a.resumes.first()
        dl_res = self.client.get(reverse('builder:resume_download', kwargs={'pk': r.pk}))
        self.assertEqual(dl_res.status_code, 200)
        self.assertEqual(dl_res['Content-Type'], 'application/pdf')

        # Public download tracking
        self.client.logout()
        self.portfolio_a.is_published = True
        self.portfolio_a.allow_resume_download = True
        self.portfolio_a.save()
        pub_dl = self.client.get(reverse('builder:public_portfolio_resume', kwargs={'slug': self.portfolio_a.slug}))
        self.assertEqual(pub_dl.status_code, 200)
        self.assertEqual(Analytics.objects.filter(portfolio=self.portfolio_a, event_type='resume_download').count(), 1)

    def test_cross_user_data_isolation(self):
        resume_a = Resume.objects.create(portfolio=self.portfolio_a, title='Alice Resume')
        self.client.force_login(self.user_b)

        # User B cannot access User A's editor, preview, delete, duplicate, autosave, or resume download
        self.assertEqual(self.client.get(reverse('builder:portfolio_editor', kwargs={'pk': self.portfolio_a.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse('builder:portfolio_preview', kwargs={'pk': self.portfolio_a.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse('builder:portfolio_delete', kwargs={'pk': self.portfolio_a.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse('builder:portfolio_duplicate', kwargs={'pk': self.portfolio_a.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse('builder:resume_download', kwargs={'pk': resume_a.pk})).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse('builder:api_portfolio_autosave', kwargs={'pk': self.portfolio_a.pk}),
                data=json.dumps({'portfolio_title': 'Hacked'}),
                content_type='application/json',
            ).status_code,
            404,
        )
        self.portfolio_a.refresh_from_db()
        self.assertNotEqual(self.portfolio_a.portfolio_title, 'Hacked')

    def test_seed_demo_command_is_idempotent_and_private_example(self):
        call_command('seed_demo')
        call_command('seed_demo')
        self.assertEqual(Portfolio.objects.filter(slug='aarav-nair-demo').count(), 1)
        self.assertEqual(Portfolio.objects.filter(slug='sakthi-vel-example').count(), 1)
        sakthi_p = Portfolio.objects.get(slug='sakthi-vel-example')
        self.assertFalse(sakthi_p.is_published)
        self.assertEqual(sakthi_p.experiences.count(), 0)
        self.assertEqual(sakthi_p.certifications.count(), 0)
        self.assertEqual(sakthi_p.achievements.count(), 0)

    def test_all_14_templates_gallery_sample_preview_and_use_template(self):
        ensure_default_templates()
        self.assertEqual(len(PORTFOLIO_TEMPLATES), 14)
        self.assertEqual(PortfolioTemplate.objects.filter(is_active=True).count(), 14)

        # Gallery page renders
        gallery_res = self.client.get(reverse('builder:template_gallery'))
        self.assertEqual(gallery_res.status_code, 200)
        self.assertContains(gallery_res, 'Dark Magic')
        self.assertContains(gallery_res, 'Liquid Blood')

        # All 14 live sample previews render Sakthi's sample data without touching DB
        initial_portfolio_count = Portfolio.objects.count()
        for tpl in PORTFOLIO_TEMPLATES:
            res = self.client.get(reverse('builder:template_preview', kwargs={'identifier': tpl['identifier']}))
            self.assertEqual(res.status_code, 200)
            self.assertContains(res, 'Sakthi')
            self.assertContains(res, 'Mountzion College of Engineering and Technology')
            self.assertContains(res, 'College Lab Asset Management System')
        self.assertEqual(Portfolio.objects.count(), initial_portfolio_count)

        # Sample resume PDF download
        sample_pdf = self.client.get(reverse('builder:template_sample_resume', kwargs={'identifier': 'liquid-blood'}))
        self.assertEqual(sample_pdf.status_code, 200)
        self.assertEqual(sample_pdf['Content-Type'], 'application/pdf')
        self.assertTrue(sample_pdf.content.startswith(b'%PDF'))

        # Anonymous Use Template redirects to login
        anon_use = self.client.get(reverse('builder:use_template', kwargs={'identifier': 'dark-magic'}))
        self.assertEqual(anon_use.status_code, 302)
        self.assertIn('/login/', anon_use.url)

        # Authenticated Use Template switches template while preserving existing content
        Skill.objects.create(portfolio=self.portfolio_a, name='Python', proficiency=95)
        self.client.force_login(self.user_a)
        use_res = self.client.get(
            f"{reverse('builder:use_template', kwargs={'identifier': 'neural-core'})}?portfolio={self.portfolio_a.pk}"
        )
        self.assertRedirects(use_res, reverse('builder:portfolio_editor', kwargs={'pk': self.portfolio_a.pk}))
        self.portfolio_a.refresh_from_db()
        self.assertEqual(self.portfolio_a.selected_template.identifier, 'neural-core')
        self.assertEqual(self.portfolio_a.skills.count(), 1)

        # Favorite toggle API persists to MySQL
        fav_url = reverse('builder:api_template_favorite', kwargs={'identifier': 'cosmic-orbit'})
        fav_res = self.client.post(fav_url)
        self.assertEqual(fav_res.status_code, 200)
        self.assertTrue(fav_res.json()['favorited'])
        self.assertTrue(TemplateFavorite.objects.filter(user=self.user_a, template__identifier='cosmic-orbit').exists())
