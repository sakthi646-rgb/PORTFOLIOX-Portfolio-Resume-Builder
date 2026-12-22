from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .utils import validate_certificate_file, validate_hex_color, validate_safe_url


class PortfolioTemplate(models.Model):
    """Pre-built portfolio visual themes available in the platform."""

    name = models.CharField(max_length=100)
    identifier = models.SlugField(max_length=60, unique=True)
    description = models.TextField()
    preview_image = models.ImageField(upload_to='templates/previews/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'Portfolio Template'
        verbose_name_plural = 'Portfolio Templates'

    def __str__(self):
        return self.name


class Portfolio(models.Model):
    """Core user portfolio containing personal profile, branding, and publish settings."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolios')
    portfolio_title = models.CharField(max_length=150)
    full_name = models.CharField(max_length=150)
    professional_title = models.CharField(max_length=150, blank=True)
    slug = models.SlugField(max_length=160, unique=True, db_index=True)
    profile_picture = models.ImageField(upload_to='portfolios/profiles/', blank=True, null=True)
    biography = models.TextField(blank=True)

    email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=120, blank=True)
    github_url = models.URLField(blank=True, validators=[validate_safe_url])
    linkedin_url = models.URLField(blank=True, validators=[validate_safe_url])
    personal_website = models.URLField(blank=True, validators=[validate_safe_url])

    selected_template = models.ForeignKey(
        PortfolioTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='portfolios',
    )
    primary_color = models.CharField(max_length=20, default='#7C3AED', validators=[validate_hex_color])
    secondary_color = models.CharField(max_length=20, default='#06B6D4', validators=[validate_hex_color])
    is_published = models.BooleanField(default=False, db_index=True)

    # Privacy controls for public view
    show_email_public = models.BooleanField(default=True)
    show_phone_public = models.BooleanField(default=False)
    allow_resume_download = models.BooleanField(default=True)
    show_contact_form = models.BooleanField(default=True)

    # Guided creation wizard state
    current_step = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(8)],
    )
    completed_steps = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'is_published']),
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return f'{self.portfolio_title} ({self.full_name})'

    def get_absolute_url(self):
        return reverse('builder:public_portfolio', kwargs={'slug': self.slug})

    def get_template_identifier(self):
        if self.selected_template and self.selected_template.is_active:
            return self.selected_template.identifier
        return 'minimal-professional'

    def ensure_default_sections(self):
        """Create default ordered sections if none exist yet."""
        if self.sections.exists():
            return
        defaults = [
            ('about', 1),
            ('skills', 2),
            ('experience', 3),
            ('projects', 4),
            ('education', 5),
            ('certifications', 6),
            ('achievements', 7),
            ('contact', 8),
        ]
        PortfolioSection.objects.bulk_create(
            [
                PortfolioSection(portfolio=self, section_name=name, display_order=order, is_visible=True)
                for name, order in defaults
            ]
        )

    def generate_unique_slug(self, base_text: str) -> str:
        base_slug = slugify(base_text) or 'portfolio'
        candidate = base_slug[:150]
        counter = 1
        while Portfolio.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            suffix = f'-{counter}'
            candidate = f'{base_slug[:150 - len(suffix)]}{suffix}'
            counter += 1
        return candidate

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.generate_unique_slug(self.portfolio_title or self.full_name)
        super().save(*args, **kwargs)
        self.ensure_default_sections()

    @property
    def completion_percentage(self) -> int:
        checks = [
            bool(self.full_name and self.professional_title),
            bool(self.biography),
            bool(self.email or self.location or self.github_url or self.linkedin_url),
            self.skills.exists(),
            self.educations.exists(),
            self.projects.exists(),
            bool(self.selected_template_id),
            self.is_published,
        ]
        return int(round((sum(checks) / len(checks)) * 100))


class Skill(models.Model):
    """Technical or soft skill belonging to a portfolio."""

    CATEGORY_CHOICES = [
        ('Programming Languages', 'Programming Languages'),
        ('Frontend Development', 'Frontend Development'),
        ('Backend Development', 'Backend Development'),
        ('Database', 'Database'),
        ('Artificial Intelligence', 'Artificial Intelligence'),
        ('Tools and Technologies', 'Tools and Technologies'),
        ('Soft Skills', 'Soft Skills'),
        ('Other', 'Other'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='skills')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=60, choices=CATEGORY_CHOICES, default='Programming Languages')
    proficiency = models.PositiveSmallIntegerField(
        default=80,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['portfolio', 'name'], name='unique_skill_per_portfolio'),
        ]

    def clean(self):
        if self.name:
            self.name = self.name.strip()
        if self.portfolio_id and self.name:
            duplicate = (
                Skill.objects.filter(portfolio_id=self.portfolio_id, name__iexact=self.name)
                .exclude(pk=self.pk)
                .exists()
            )
            if duplicate:
                raise ValidationError({'name': f'The skill "{self.name}" already exists in this portfolio.'})

    def __str__(self):
        return f'{self.name} ({self.proficiency}%)'


class Education(models.Model):
    """Academic education entry."""

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='educations')
    institution_name = models.CharField(max_length=200)
    degree = models.CharField(max_length=150)
    department = models.CharField(max_length=150, blank=True)
    start_year = models.PositiveIntegerField(validators=[MinValueValidator(1950), MaxValueValidator(2100)])
    end_year = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1950), MaxValueValidator(2100)],
    )
    grade_or_cgpa = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_year', '-end_year', 'id']
        verbose_name_plural = 'Education Entries'

    def clean(self):
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValidationError({'end_year': 'End year cannot be earlier than start year.'})

    def __str__(self):
        return f'{self.degree} - {self.institution_name}'


class Experience(models.Model):
    """Work, internship, or leadership experience entry."""

    EMPLOYMENT_CHOICES = [
        ('Full-time', 'Full-time'),
        ('Part-time', 'Part-time'),
        ('Internship', 'Internship'),
        ('Freelance', 'Freelance'),
        ('Contract', 'Contract'),
        ('Open Source', 'Open Source'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='experiences')
    company_name = models.CharField(max_length=200)
    job_title = models.CharField(max_length=150)
    employment_type = models.CharField(max_length=40, choices=EMPLOYMENT_CHOICES, default='Full-time')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    currently_working = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['-currently_working', '-start_date', 'id']

    def clean(self):
        if self.currently_working:
            self.end_date = None
        elif self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date cannot be earlier than start date.'})

    def __str__(self):
        return f'{self.job_title} at {self.company_name}'


class Project(models.Model):
    """Portfolio project entry with optional thumbnail, tech stack, and links."""

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='projects')
    title = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to='portfolios/projects/', blank=True, null=True)
    technologies_used = models.CharField(max_length=300, blank=True, help_text='Comma-separated technologies')
    github_url = models.URLField(blank=True, validators=[validate_safe_url])
    live_demo_url = models.URLField(blank=True, validators=[validate_safe_url])
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-is_featured', 'display_order', 'id']

    @property
    def tech_list(self):
        return [item.strip() for item in self.technologies_used.split(',') if item.strip()]

    def __str__(self):
        return self.title


class Certification(models.Model):
    """Professional or academic certification."""

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='certifications')
    certificate_name = models.CharField(max_length=200)
    issuing_organization = models.CharField(max_length=200)
    issue_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True, validators=[validate_safe_url])
    certificate_file = models.FileField(
        upload_to='portfolios/certificates/',
        blank=True,
        null=True,
        validators=[validate_certificate_file],
    )

    class Meta:
        ordering = ['-issue_date', 'id']

    def __str__(self):
        return f'{self.certificate_name} ({self.issuing_organization})'


class Achievement(models.Model):
    """Award, hackathon placement, or milestone."""

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='achievements')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    achievement_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-achievement_date', 'id']

    def __str__(self):
        return self.title


class Resume(models.Model):
    """Saved resume configuration linked to a portfolio for PDF generation."""

    TEMPLATE_CHOICES = [
        ('ats-friendly', 'ATS Friendly'),
        ('modern-professional', 'Modern Professional'),
        ('creative-resume', 'Creative Resume'),
        ('executive-resume', 'Executive Resume'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='resumes')
    title = models.CharField(max_length=150)
    selected_template = models.CharField(max_length=50, choices=TEMPLATE_CHOICES, default='ats-friendly')
    accent_color = models.CharField(max_length=20, default='#1E293B', validators=[validate_hex_color])
    custom_summary = models.TextField(blank=True)
    include_sections = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def get_included_sections(self):
        defaults = {
            'summary': True,
            'skills': True,
            'experience': True,
            'projects': True,
            'education': True,
            'certifications': True,
            'achievements': True,
        }
        if isinstance(self.include_sections, dict):
            defaults.update(self.include_sections)
        return defaults

    def __str__(self):
        return f'{self.title} ({self.get_selected_template_display()})'


class Analytics(models.Model):
    """Privacy-conscious portfolio analytics events."""

    EVENT_CHOICES = [
        ('view', 'Portfolio View'),
        ('resume_download', 'Resume Download'),
        ('contact_submit', 'Contact Submission'),
    ]
    DEVICE_CHOICES = [
        ('desktop', 'Desktop'),
        ('tablet', 'Tablet'),
        ('mobile', 'Mobile'),
        ('other', 'Other'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='analytics_events')
    event_type = models.CharField(max_length=30, choices=EVENT_CHOICES, db_index=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    visitor_id = models.CharField(max_length=64, blank=True, db_index=True)
    device_category = models.CharField(max_length=20, choices=DEVICE_CHOICES, default='desktop')

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Analytics Event'
        verbose_name_plural = 'Analytics Events'
        indexes = [
            models.Index(fields=['portfolio', 'event_type', 'timestamp']),
        ]

    def __str__(self):
        return f'{self.portfolio.slug} - {self.event_type} ({self.device_category})'


class ContactMessage(models.Model):
    """Public contact form submissions routed to the portfolio owner."""

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='contact_messages')
    sender_name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} from {self.sender_name}'


class PortfolioSection(models.Model):
    """Per-portfolio section display ordering and visibility toggle."""

    SECTION_CHOICES = [
        ('about', 'About'),
        ('skills', 'Skills'),
        ('experience', 'Experience'),
        ('projects', 'Projects'),
        ('education', 'Education'),
        ('certifications', 'Certifications'),
        ('achievements', 'Achievements'),
        ('contact', 'Contact'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='sections')
    section_name = models.CharField(max_length=30, choices=SECTION_CHOICES)
    display_order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['portfolio', 'section_name'], name='unique_section_per_portfolio'),
        ]

    def __str__(self):
        return f'{self.portfolio.slug}: {self.get_section_name_display()} (#{self.display_order})'


class TemplateFavorite(models.Model):
    """Saved favorite portfolio templates per user."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorite_templates')
    template = models.ForeignKey(PortfolioTemplate, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'template'], name='unique_favorite_template_per_user'),
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.template.identifier}'
