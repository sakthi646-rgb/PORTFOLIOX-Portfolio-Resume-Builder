from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import (
    Achievement,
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
from .utils import validate_and_optimize_image


class StyledFormMixin:
    """Apply consistent Bootstrap 5 form classes to fields."""

    def _apply_bootstrap_classes(self):
        for _, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput,)):
                existing = widget.attrs.get('class', '')
                widget.attrs['class'] = f'{existing} form-check-input'.strip()
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                existing = widget.attrs.get('class', '')
                widget.attrs['class'] = f'{existing} form-select'.strip()
            elif isinstance(widget, forms.RadioSelect):
                continue
            else:
                existing = widget.attrs.get('class', '')
                if 'form-range' not in existing:
                    widget.attrs['class'] = f'{existing} form-control'.strip()


class UserRegistrationForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=100, required=False)
    last_name = forms.CharField(max_length=100, required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['first_name'].widget.attrs['placeholder'] = 'First name'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Last name'
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email address already exists.')
        return email


class CustomAuthenticationForm(StyledFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'


class AccountProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('This email address is already linked to another account.')
        return email


class CustomPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class PortfolioForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Portfolio
        fields = (
            'portfolio_title',
            'full_name',
            'professional_title',
            'slug',
            'profile_picture',
            'biography',
            'email',
            'phone_number',
            'location',
            'github_url',
            'linkedin_url',
            'personal_website',
            'selected_template',
            'primary_color',
            'secondary_color',
            'is_published',
            'show_email_public',
            'show_phone_public',
            'allow_resume_download',
            'show_contact_form',
        )
        widgets = {
            'biography': forms.Textarea(attrs={'rows': 4}),
            'primary_color': forms.TextInput(attrs={'type': 'color', 'class': 'form-control form-control-color'}),
            'secondary_color': forms.TextInput(attrs={'type': 'color', 'class': 'form-control form-control-color'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['selected_template'].queryset = PortfolioTemplate.objects.filter(is_active=True)
        self.fields['slug'].required = False
        self._apply_bootstrap_classes()
        self.fields['primary_color'].widget.attrs['class'] = 'form-control form-control-color'
        self.fields['secondary_color'].widget.attrs['class'] = 'form-control form-control-color'

    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')
        if image and hasattr(image, 'read'):
            return validate_and_optimize_image(image, max_dimension=(800, 800))
        return image


class PortfolioPersonalInfoForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Portfolio
        fields = (
            'portfolio_title',
            'full_name',
            'professional_title',
            'slug',
            'profile_picture',
            'biography',
            'email',
            'phone_number',
            'location',
            'github_url',
            'linkedin_url',
            'personal_website',
        )
        widgets = {
            'biography': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False
        self._apply_bootstrap_classes()

    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')
        if image and hasattr(image, 'read'):
            return validate_and_optimize_image(image, max_dimension=(800, 800))
        return image


class PortfolioAppearanceForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Portfolio
        fields = (
            'selected_template',
            'primary_color',
            'secondary_color',
            'is_published',
            'show_email_public',
            'show_phone_public',
            'allow_resume_download',
            'show_contact_form',
        )
        widgets = {
            'primary_color': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color': forms.TextInput(attrs={'type': 'color'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['selected_template'].queryset = PortfolioTemplate.objects.filter(is_active=True)
        self._apply_bootstrap_classes()
        self.fields['primary_color'].widget.attrs['class'] = 'form-control form-control-color'
        self.fields['secondary_color'].widget.attrs['class'] = 'form-control form-control-color'


class SkillForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Skill
        fields = ('name', 'category', 'proficiency', 'display_order')
        widgets = {
            'proficiency': forms.NumberInput(attrs={'type': 'range', 'min': 0, 'max': 100, 'class': 'form-range'}),
        }

    def __init__(self, *args, portfolio=None, **kwargs):
        self.portfolio = portfolio
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['proficiency'].widget.attrs['class'] = 'form-range'

    def clean(self):
        cleaned = super().clean()
        name = (cleaned.get('name') or '').strip()
        cleaned['name'] = name
        portfolio = self.portfolio or getattr(self.instance, 'portfolio', None)
        if portfolio and name:
            qs = Skill.objects.filter(portfolio=portfolio, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('name', f'Skill "{name}" already exists in this portfolio.')
        return cleaned


class EducationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Education
        fields = (
            'institution_name',
            'degree',
            'department',
            'start_year',
            'end_year',
            'grade_or_cgpa',
            'description',
        )
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ExperienceForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Experience
        fields = (
            'company_name',
            'job_title',
            'employment_type',
            'start_date',
            'end_date',
            'currently_working',
            'description',
        )
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ProjectForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = (
            'title',
            'description',
            'image',
            'technologies_used',
            'github_url',
            'live_demo_url',
            'is_featured',
            'display_order',
        )
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'read'):
            return validate_and_optimize_image(image, max_dimension=(1280, 960))
        return image


class CertificationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Certification
        fields = (
            'certificate_name',
            'issuing_organization',
            'issue_date',
            'credential_url',
            'certificate_file',
        )
        widgets = {'issue_date': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class AchievementForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Achievement
        fields = ('title', 'description', 'achievement_date')
        widgets = {
            'achievement_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ResumeForm(StyledFormMixin, forms.ModelForm):
    include_summary = forms.BooleanField(required=False, initial=True, label='Include Professional Summary')
    include_skills = forms.BooleanField(required=False, initial=True, label='Include Skills')
    include_experience = forms.BooleanField(required=False, initial=True, label='Include Experience')
    include_projects = forms.BooleanField(required=False, initial=True, label='Include Projects')
    include_education = forms.BooleanField(required=False, initial=True, label='Include Education')
    include_certifications = forms.BooleanField(required=False, initial=True, label='Include Certifications')
    include_achievements = forms.BooleanField(required=False, initial=True, label='Include Achievements')

    class Meta:
        model = Resume
        fields = ('portfolio', 'title', 'selected_template', 'accent_color', 'custom_summary')
        widgets = {
            'accent_color': forms.TextInput(attrs={'type': 'color'}),
            'custom_summary': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Optional override for your portfolio biography...'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['portfolio'].queryset = Portfolio.objects.filter(user=user)
        self._apply_bootstrap_classes()
        self.fields['accent_color'].widget.attrs['class'] = 'form-control form-control-color'
        if self.instance and self.instance.pk:
            sections = self.instance.get_included_sections()
            for key in ('summary', 'skills', 'experience', 'projects', 'education', 'certifications', 'achievements'):
                self.fields[f'include_{key}'].initial = sections.get(key, True)

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.include_sections = {
            key: bool(self.cleaned_data.get(f'include_{key}', True))
            for key in ('summary', 'skills', 'experience', 'projects', 'education', 'certifications', 'achievements')
        }
        if commit:
            instance.save()
        return instance


class ContactMessageForm(StyledFormMixin, forms.ModelForm):
    # Honeypot anti-spam field (must stay empty)
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ('sender_name', 'email', 'subject', 'message')
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['sender_name'].widget.attrs['placeholder'] = 'Your full name'
        self.fields['email'].widget.attrs['placeholder'] = 'your.email@example.com'
        self.fields['subject'].widget.attrs['placeholder'] = 'How can I help?'
        self.fields['message'].widget.attrs['placeholder'] = 'Write your message here...'

    def clean_website_hp(self):
        hp = self.cleaned_data.get('website_hp', '')
        if hp:
            raise ValidationError('Spam detected.')
        return hp
