import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView, ListView, TemplateView

from .api_views import build_portfolio_render_context
from .forms import (
    AchievementForm,
    CertificationForm,
    EducationForm,
    ExperienceForm,
    PortfolioAppearanceForm,
    PortfolioForm,
    PortfolioPersonalInfoForm,
    ProjectForm,
    ResumeForm,
    SkillForm,
)
from .models import (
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
from .resume_generator import generate_resume_pdf_bytes
from .template_catalog import PORTFOLIO_TEMPLATES, RESUME_TEMPLATES, ensure_default_templates


def _get_active_portfolio(request, portfolio_id=None):
    """Return requested owned portfolio or the user's most recently updated portfolio."""
    qs = Portfolio.objects.filter(user=request.user)
    if portfolio_id:
        return get_object_or_404(qs, pk=portfolio_id)
    pid = request.GET.get('portfolio') or request.POST.get('portfolio_id')
    if pid and str(pid).isdigit():
        found = qs.filter(pk=int(pid)).first()
        if found:
            return found
    return qs.first()


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'builder/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ensure_default_templates()
        user = self.request.user
        portfolios = Portfolio.objects.filter(user=user).select_related('selected_template')
        total_portfolios = portfolios.count()
        published_portfolios = portfolios.filter(is_published=True).count()

        analytics_qs = Analytics.objects.filter(portfolio__user=user)
        total_views = analytics_qs.filter(event_type='view').count()
        resume_downloads = analytics_qs.filter(event_type='resume_download').count()
        unread_messages = ContactMessage.objects.filter(portfolio__user=user, is_read=False).count()

        if total_portfolios > 0:
            avg_completion = int(round(sum(p.completion_percentage for p in portfolios) / total_portfolios))
        else:
            avg_completion = 0

        # Last 14 days real analytics series for dashboard chart
        today = timezone.localdate()
        start_day = today - timedelta(days=13)
        daily_rows = (
            analytics_qs.filter(timestamp__date__gte=start_day, event_type='view')
            .annotate(day=TruncDate('timestamp'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        counts_by_day = {row['day']: row['count'] for row in daily_rows}
        chart_labels = []
        chart_values = []
        for offset in range(14):
            day = start_day + timedelta(days=offset)
            chart_labels.append(day.strftime('%b %d'))
            chart_values.append(counts_by_day.get(day, 0))

        # Recent real activity feed derived from DB records
        recent_activity = []
        for p in portfolios[:4]:
            recent_activity.append({
                'icon': 'bi-collection',
                'title': f'Updated "{p.portfolio_title}"',
                'subtitle': 'Published' if p.is_published else 'Draft',
                'timestamp': p.updated_at,
                'url': reverse('builder:portfolio_editor', kwargs={'pk': p.pk}),
            })
        for msg in ContactMessage.objects.filter(portfolio__user=user).select_related('portfolio')[:3]:
            recent_activity.append({
                'icon': 'bi-envelope',
                'title': f'Message from {msg.sender_name}',
                'subtitle': f'{msg.portfolio.portfolio_title}: {msg.subject}',
                'timestamp': msg.created_at,
                'url': reverse('builder:message_list'),
            })
        recent_activity.sort(key=lambda item: item['timestamp'], reverse=True)

        recommended_3d = [t for t in PORTFOLIO_TEMPLATES if t.get('is_3d')][:4]
        favorite_identifiers = set(
            TemplateFavorite.objects.filter(user=user).values_list('template__identifier', flat=True)
        )
        resumes_count = Resume.objects.filter(portfolio__user=user).count()

        ctx.update({
            'total_portfolios': total_portfolios,
            'published_portfolios': published_portfolios,
            'total_views': total_views,
            'resume_downloads': resume_downloads,
            'resumes_count': resumes_count,
            'unread_messages': unread_messages,
            'profile_completion': avg_completion,
            'recent_portfolios': portfolios[:6],
            'recent_activity': recent_activity[:6],
            'recommended_3d_templates': recommended_3d,
            'favorite_identifiers': favorite_identifiers,
            'chart_labels_json': json.dumps(chart_labels),
            'chart_values_json': json.dumps(chart_values),
        })
        return ctx


class PortfolioListView(LoginRequiredMixin, ListView):
    model = Portfolio
    template_name = 'builder/portfolio_list.html'
    context_object_name = 'portfolios'

    def get_queryset(self):
        qs = Portfolio.objects.filter(user=self.request.user).select_related('selected_template')
        q = (self.request.GET.get('q') or '').strip()
        status = self.request.GET.get('status', '')
        if q:
            qs = qs.filter(
                Q(portfolio_title__icontains=q)
                | Q(full_name__icontains=q)
                | Q(professional_title__icontains=q)
            )
        if status == 'published':
            qs = qs.filter(is_published=True)
        elif status == 'draft':
            qs = qs.filter(is_published=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['search_query'] = self.request.GET.get('q', '')
        ctx['status_filter'] = self.request.GET.get('status', '')
        return ctx


@login_required
def portfolio_create_view(request):
    """Create a new portfolio (Step 1) and launch the guided wizard."""
    ensure_default_templates()
    default_template = PortfolioTemplate.objects.filter(identifier='minimal-professional', is_active=True).first()
    if request.method == 'POST':
        form = PortfolioPersonalInfoForm(request.POST, request.FILES)
        if form.is_valid():
            portfolio = form.save(commit=False)
            portfolio.user = request.user
            portfolio.selected_template = default_template
            portfolio.current_step = 2
            portfolio.completed_steps = [1]
            portfolio.save()
            messages.success(request, f'Portfolio "{portfolio.portfolio_title}" created! Continue with Step 2.')
            return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=2)
    else:
        initial = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
        }
        form = PortfolioPersonalInfoForm(initial=initial)

    return render(request, 'builder/portfolio_create.html', {'form': form})


@login_required
def portfolio_wizard_view(request, pk, step=1):
    """8-step guided portfolio builder saving progress to DB at every step."""
    ensure_default_templates()
    portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
    step = max(1, min(8, int(step)))

    wizard_steps = [
        (1, 'Personal Info'),
        (2, 'Education'),
        (3, 'Skills'),
        (4, 'Experience'),
        (5, 'Projects'),
        (6, 'Certs & Awards'),
        (7, 'Template'),
        (8, 'Preview & Publish'),
    ]

    def mark_step_completed(completed_step):
        steps_list = list(portfolio.completed_steps or [])
        if completed_step not in steps_list:
            steps_list.append(completed_step)
        portfolio.completed_steps = sorted(steps_list)
        portfolio.current_step = min(8, max(portfolio.current_step, completed_step + 1))
        portfolio.save(update_fields=['completed_steps', 'current_step', 'updated_at'])

    context = {
        'portfolio': portfolio,
        'step': step,
        'wizard_steps': wizard_steps,
        'progress_percent': int(round((step / 8) * 100)),
    }

    if step == 1:
        if request.method == 'POST':
            form = PortfolioPersonalInfoForm(request.POST, request.FILES, instance=portfolio)
            if form.is_valid():
                obj = form.save()
                mark_step_completed(1)
                messages.success(request, 'Personal information saved.')
                return redirect('builder:portfolio_wizard', pk=obj.pk, step=2)
        else:
            form = PortfolioPersonalInfoForm(instance=portfolio)
        context['form'] = form

    elif step == 2:
        if request.method == 'POST':
            if request.POST.get('action') == 'next_step':
                mark_step_completed(2)
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=3)
            form = EducationForm(request.POST)
            if form.is_valid():
                edu = form.save(commit=False)
                edu.portfolio = portfolio
                edu.save()
                mark_step_completed(2)
                messages.success(request, 'Education entry added.')
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=2)
        else:
            form = EducationForm()
        context['form'] = form
        context['items'] = portfolio.educations.all()

    elif step == 3:
        if request.method == 'POST':
            if request.POST.get('action') == 'next_step':
                mark_step_completed(3)
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=4)
            form = SkillForm(request.POST, portfolio=portfolio)
            if form.is_valid():
                skill = form.save(commit=False)
                skill.portfolio = portfolio
                skill.save()
                mark_step_completed(3)
                messages.success(request, f'Skill "{skill.name}" added.')
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=3)
        else:
            form = SkillForm(portfolio=portfolio)
        context['form'] = form
        context['items'] = portfolio.skills.all()

    elif step == 4:
        if request.method == 'POST':
            if request.POST.get('action') == 'next_step':
                mark_step_completed(4)
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=5)
            form = ExperienceForm(request.POST)
            if form.is_valid():
                exp = form.save(commit=False)
                exp.portfolio = portfolio
                exp.save()
                mark_step_completed(4)
                messages.success(request, 'Experience entry added.')
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=4)
        else:
            form = ExperienceForm()
        context['form'] = form
        context['items'] = portfolio.experiences.all()

    elif step == 5:
        if request.method == 'POST':
            if request.POST.get('action') == 'next_step':
                mark_step_completed(5)
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=6)
            form = ProjectForm(request.POST, request.FILES)
            if form.is_valid():
                proj = form.save(commit=False)
                proj.portfolio = portfolio
                proj.save()
                mark_step_completed(5)
                messages.success(request, f'Project "{proj.title}" added.')
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=5)
        else:
            form = ProjectForm()
        context['form'] = form
        context['items'] = portfolio.projects.all()

    elif step == 6:
        cert_form = CertificationForm(prefix='cert')
        ach_form = AchievementForm(prefix='ach')
        if request.method == 'POST':
            action = request.POST.get('action')
            if action == 'next_step':
                mark_step_completed(6)
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=7)
            if action == 'add_cert':
                cert_form = CertificationForm(request.POST, request.FILES, prefix='cert')
                if cert_form.is_valid():
                    cert = cert_form.save(commit=False)
                    cert.portfolio = portfolio
                    cert.save()
                    mark_step_completed(6)
                    messages.success(request, 'Certification added.')
                    return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=6)
            elif action == 'add_ach':
                ach_form = AchievementForm(request.POST, prefix='ach')
                if ach_form.is_valid():
                    ach = ach_form.save(commit=False)
                    ach.portfolio = portfolio
                    ach.save()
                    mark_step_completed(6)
                    messages.success(request, 'Achievement added.')
                    return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=6)
        context['cert_form'] = cert_form
        context['ach_form'] = ach_form
        context['certifications'] = portfolio.certifications.all()
        context['achievements'] = portfolio.achievements.all()

    elif step == 7:
        if request.method == 'POST':
            form = PortfolioAppearanceForm(request.POST, instance=portfolio)
            if form.is_valid():
                form.save()
                mark_step_completed(7)
                messages.success(request, 'Template and appearance saved.')
                return redirect('builder:portfolio_wizard', pk=portfolio.pk, step=8)
        else:
            form = PortfolioAppearanceForm(instance=portfolio)
        context['form'] = form
        context['templates'] = PortfolioTemplate.objects.filter(is_active=True)
        context['template_meta_list'] = PORTFOLIO_TEMPLATES

    elif step == 8:
        if request.method == 'POST':
            publish_action = request.POST.get('publish_action')
            if publish_action == 'publish':
                portfolio.is_published = True
                portfolio.save(update_fields=['is_published', 'updated_at'])
                mark_step_completed(8)
                messages.success(request, 'Congratulations! Your portfolio is now live.')
                return redirect('builder:portfolio_list')
            elif publish_action == 'save_draft':
                portfolio.is_published = False
                portfolio.save(update_fields=['is_published', 'updated_at'])
                mark_step_completed(8)
                messages.info(request, 'Portfolio saved as private draft.')
                return redirect('builder:portfolio_list')
        context['preview_ctx'] = build_portfolio_render_context(portfolio, request=request, is_preview=True)

    return render(request, 'builder/portfolio_wizard.html', context)


@login_required
def portfolio_editor_view(request, pk):
    """Professional split-screen live portfolio editor."""
    ensure_default_templates()
    portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
    if request.method == 'POST':
        form = PortfolioForm(request.POST, request.FILES, instance=portfolio)
        if form.is_valid():
            form.save()
            messages.success(request, 'Portfolio changes saved.')
            return redirect('builder:portfolio_editor', pk=portfolio.pk)
    else:
        form = PortfolioForm(instance=portfolio)

    preview_ctx = build_portfolio_render_context(portfolio, request=request, is_preview=True)
    return render(
        request,
        'builder/portfolio_editor.html',
        {
            'portfolio': portfolio,
            'form': form,
            'templates': PortfolioTemplate.objects.filter(is_active=True),
            'sections': portfolio.sections.all().order_by('display_order', 'id'),
            'preview_ctx': preview_ctx,
        },
    )


@login_required
def portfolio_preview_view(request, pk):
    """Owner-only full preview (works for drafts without tracking visitor analytics)."""
    portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
    ctx = build_portfolio_render_context(portfolio, request=request, is_preview=True)
    return render(request, 'portfolios/public_portfolio.html', ctx)


@login_required
@require_POST
def portfolio_toggle_publish_view(request, pk):
    portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
    portfolio.is_published = not portfolio.is_published
    portfolio.save(update_fields=['is_published', 'updated_at'])
    state = 'published' if portfolio.is_published else 'unpublished (draft)'
    messages.success(request, f'"{portfolio.portfolio_title}" is now {state}.')
    return redirect(request.META.get('HTTP_REFERER') or 'builder:portfolio_list')


@login_required
@require_POST
def portfolio_duplicate_view(request, pk):
    """Deep-copy an existing portfolio and all its sections and entries."""
    source = get_object_or_404(Portfolio, pk=pk, user=request.user)
    with transaction.atomic():
        new_title = f'{source.portfolio_title} (Copy)'[:150]
        copy_obj = Portfolio(
            user=request.user,
            portfolio_title=new_title,
            full_name=source.full_name,
            professional_title=source.professional_title,
            slug='',
            profile_picture=source.profile_picture,
            biography=source.biography,
            email=source.email,
            phone_number=source.phone_number,
            location=source.location,
            github_url=source.github_url,
            linkedin_url=source.linkedin_url,
            personal_website=source.personal_website,
            selected_template=source.selected_template,
            primary_color=source.primary_color,
            secondary_color=source.secondary_color,
            is_published=False,
            show_email_public=source.show_email_public,
            show_phone_public=source.show_phone_public,
            allow_resume_download=source.allow_resume_download,
            show_contact_form=source.show_contact_form,
            current_step=source.current_step,
            completed_steps=list(source.completed_steps or []),
        )
        copy_obj.slug = copy_obj.generate_unique_slug(new_title)
        copy_obj.save()

        # Sync section ordering and visibility
        copy_obj.sections.all().delete()
        PortfolioSection.objects.bulk_create([
            PortfolioSection(
                portfolio=copy_obj,
                section_name=sec.section_name,
                display_order=sec.display_order,
                is_visible=sec.is_visible,
            )
            for sec in source.sections.all()
        ])

        Skill.objects.bulk_create([
            Skill(
                portfolio=copy_obj,
                name=s.name,
                category=s.category,
                proficiency=s.proficiency,
                display_order=s.display_order,
            )
            for s in source.skills.all()
        ])
        Education.objects.bulk_create([
            Education(
                portfolio=copy_obj,
                institution_name=e.institution_name,
                degree=e.degree,
                department=e.department,
                start_year=e.start_year,
                end_year=e.end_year,
                grade_or_cgpa=e.grade_or_cgpa,
                description=e.description,
            )
            for e in source.educations.all()
        ])
        Experience.objects.bulk_create([
            Experience(
                portfolio=copy_obj,
                company_name=ex.company_name,
                job_title=ex.job_title,
                employment_type=ex.employment_type,
                start_date=ex.start_date,
                end_date=ex.end_date,
                currently_working=ex.currently_working,
                description=ex.description,
            )
            for ex in source.experiences.all()
        ])
        Project.objects.bulk_create([
            Project(
                portfolio=copy_obj,
                title=pr.title,
                description=pr.description,
                image=pr.image,
                technologies_used=pr.technologies_used,
                github_url=pr.github_url,
                live_demo_url=pr.live_demo_url,
                is_featured=pr.is_featured,
                display_order=pr.display_order,
            )
            for pr in source.projects.all()
        ])
        Certification.objects.bulk_create([
            Certification(
                portfolio=copy_obj,
                certificate_name=c.certificate_name,
                issuing_organization=c.issuing_organization,
                issue_date=c.issue_date,
                credential_url=c.credential_url,
                certificate_file=c.certificate_file,
            )
            for c in source.certifications.all()
        ])
        Achievement.objects.bulk_create([
            Achievement(
                portfolio=copy_obj,
                title=a.title,
                description=a.description,
                achievement_date=a.achievement_date,
            )
            for a in source.achievements.all()
        ])

    messages.success(request, f'Duplicated "{source.portfolio_title}" as "{copy_obj.portfolio_title}".')
    return redirect('builder:portfolio_list')


class PortfolioDeleteView(LoginRequiredMixin, DeleteView):
    model = Portfolio
    template_name = 'builder/portfolio_confirm_delete.html'
    success_url = reverse_lazy('builder:portfolio_list')

    def get_queryset(self):
        return Portfolio.objects.filter(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Portfolio "{self.object.portfolio_title}" deleted.')
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Sidebar Section Management Views
# ---------------------------------------------------------------------------

@login_required
def personal_info_manage_view(request):
    portfolio = _get_active_portfolio(request)
    if not portfolio:
        messages.info(request, 'Create your first portfolio to enter personal information.')
        return redirect('builder:portfolio_create')

    if request.method == 'POST':
        form = PortfolioPersonalInfoForm(request.POST, request.FILES, instance=portfolio)
        if form.is_valid():
            form.save()
            messages.success(request, 'Personal information updated.')
            return redirect(f"{reverse('builder:personal_info_manage')}?portfolio={portfolio.pk}")
    else:
        form = PortfolioPersonalInfoForm(instance=portfolio)

    return render(
        request,
        'builder/personal_info_manage.html',
        {
            'portfolio': portfolio,
            'portfolios': Portfolio.objects.filter(user=request.user),
            'form': form,
        },
    )


def _handle_section_crud(request, model_cls, form_cls, template_name, redirect_name, section_label, has_files=False, pass_portfolio_to_form=False):
    portfolio = _get_active_portfolio(request)
    portfolios = Portfolio.objects.filter(user=request.user)
    if not portfolio:
        return render(request, template_name, {'portfolio': None, 'portfolios': portfolios})

    edit_id = request.GET.get('edit') or request.POST.get('edit_id')
    edit_instance = None
    if edit_id and str(edit_id).isdigit():
        edit_instance = get_object_or_404(model_cls, pk=int(edit_id), portfolio=portfolio)

    form_kwargs = {'instance': edit_instance}
    if pass_portfolio_to_form:
        form_kwargs['portfolio'] = portfolio

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            item_id = request.POST.get('item_id')
            obj = get_object_or_404(model_cls, pk=item_id, portfolio=portfolio)
            obj.delete()
            messages.success(request, f'{section_label} deleted.')
            return redirect(f"{reverse(redirect_name)}?portfolio={portfolio.pk}")

        files = request.FILES if has_files else None
        form = form_cls(request.POST, files, **form_kwargs) if has_files else form_cls(request.POST, **form_kwargs)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.portfolio = portfolio
            obj.save()
            verb = 'updated' if edit_instance else 'added'
            messages.success(request, f'{section_label} {verb}.')
            return redirect(f"{reverse(redirect_name)}?portfolio={portfolio.pk}")
    else:
        form = form_cls(**form_kwargs)

    items = model_cls.objects.filter(portfolio=portfolio)
    return render(
        request,
        template_name,
        {
            'portfolio': portfolio,
            'portfolios': portfolios,
            'form': form,
            'items': items,
            'edit_instance': edit_instance,
        },
    )


@login_required
def skill_manage_view(request):
    return _handle_section_crud(
        request,
        Skill,
        SkillForm,
        'builder/skill_manage.html',
        'builder:skill_manage',
        'Skill',
        pass_portfolio_to_form=True,
    )


@login_required
def education_manage_view(request):
    return _handle_section_crud(
        request,
        Education,
        EducationForm,
        'builder/education_manage.html',
        'builder:education_manage',
        'Education entry',
    )


@login_required
def experience_manage_view(request):
    return _handle_section_crud(
        request,
        Experience,
        ExperienceForm,
        'builder/experience_manage.html',
        'builder:experience_manage',
        'Experience entry',
    )


@login_required
def project_manage_view(request):
    return _handle_section_crud(
        request,
        Project,
        ProjectForm,
        'builder/project_manage.html',
        'builder:project_manage',
        'Project',
        has_files=True,
    )


@login_required
def certification_manage_view(request):
    return _handle_section_crud(
        request,
        Certification,
        CertificationForm,
        'builder/certification_manage.html',
        'builder:certification_manage',
        'Certification',
        has_files=True,
    )


@login_required
def achievement_manage_view(request):
    return _handle_section_crud(
        request,
        Achievement,
        AchievementForm,
        'builder/achievement_manage.html',
        'builder:achievement_manage',
        'Achievement',
    )


# ---------------------------------------------------------------------------
# Resume Builder & PDF Generation
# ---------------------------------------------------------------------------

@login_required
def resume_list_view(request):
    resumes = Resume.objects.filter(portfolio__user=request.user).select_related('portfolio')
    portfolios = Portfolio.objects.filter(user=request.user)
    return render(
        request,
        'builder/resume_list.html',
        {
            'resumes': resumes,
            'portfolios': portfolios,
            'resume_templates': RESUME_TEMPLATES,
        },
    )


@login_required
def resume_create_view(request):
    portfolios = Portfolio.objects.filter(user=request.user)
    if not portfolios.exists():
        messages.info(request, 'Create a portfolio first so your resume can pull your profile data automatically.')
        return redirect('builder:portfolio_create')

    if request.method == 'POST':
        form = ResumeForm(request.POST, user=request.user)
        if form.is_valid():
            resume = form.save()
            messages.success(request, f'Resume "{resume.title}" created.')
            return redirect('builder:resume_edit', pk=resume.pk)
    else:
        default_portfolio = _get_active_portfolio(request)
        form = ResumeForm(
            user=request.user,
            initial={
                'portfolio': default_portfolio,
                'title': f'{default_portfolio.full_name} Resume',
                'selected_template': 'ats-friendly',
            },
        )
    return render(
        request,
        'builder/resume_form.html',
        {'form': form, 'resume_templates': RESUME_TEMPLATES, 'is_create': True},
    )


@login_required
def resume_edit_view(request, pk):
    resume = get_object_or_404(Resume, pk=pk, portfolio__user=request.user)
    if request.method == 'POST':
        form = ResumeForm(request.POST, instance=resume, user=request.user)
        if form.is_valid():
            resume = form.save()
            messages.success(request, 'Resume configuration updated.')
            return redirect('builder:resume_edit', pk=resume.pk)
    else:
        form = ResumeForm(instance=resume, user=request.user)

    portfolio = resume.portfolio
    return render(
        request,
        'builder/resume_form.html',
        {
            'form': form,
            'resume': resume,
            'portfolio': portfolio,
            'included': resume.get_included_sections(),
            'resume_templates': RESUME_TEMPLATES,
            'is_create': False,
        },
    )


@login_required
def resume_preview_view(request, pk):
    resume = get_object_or_404(Resume, pk=pk, portfolio__user=request.user)
    portfolio = resume.portfolio
    return render(
        request,
        'resumes/resume_preview.html',
        {
            'resume': resume,
            'portfolio': portfolio,
            'included': resume.get_included_sections(),
            'skills': portfolio.skills.all(),
            'educations': portfolio.educations.all(),
            'experiences': portfolio.experiences.all(),
            'projects': portfolio.projects.all(),
            'certifications': portfolio.certifications.all(),
            'achievements': portfolio.achievements.all(),
        },
    )


@login_required
def resume_download_view(request, pk):
    resume = get_object_or_404(Resume, pk=pk, portfolio__user=request.user)
    pdf_bytes = generate_resume_pdf_bytes(resume)
    filename = f'{resume.portfolio.slug}-{resume.selected_template}.pdf'
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


class ResumeDeleteView(LoginRequiredMixin, DeleteView):
    model = Resume
    template_name = 'builder/resume_confirm_delete.html'
    success_url = reverse_lazy('builder:resume_list')

    def get_queryset(self):
        return Resume.objects.filter(portfolio__user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Resume "{self.object.title}" deleted.')
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Analytics & Contact Messages
# ---------------------------------------------------------------------------

@login_required
def analytics_dashboard_view(request):
    user = request.user
    portfolios = Portfolio.objects.filter(user=user)
    selected_portfolio_id = request.GET.get('portfolio', '')
    range_key = request.GET.get('range', '30')
    granularity = request.GET.get('granularity', 'daily')
    start_str = request.GET.get('start_date', '')
    end_str = request.GET.get('end_date', '')

    today = timezone.localdate()
    if range_key == 'custom' and start_str and end_str:
        start_date = parse_date(start_str) or (today - timedelta(days=29))
        end_date = parse_date(end_str) or today
    elif range_key == '7':
        start_date = today - timedelta(days=6)
        end_date = today
    elif range_key == '90':
        start_date = today - timedelta(days=89)
        end_date = today
    else:
        range_key = '30'
        start_date = today - timedelta(days=29)
        end_date = today

    if end_date < start_date:
        start_date, end_date = end_date, start_date

    events_qs = Analytics.objects.filter(
        portfolio__user=user,
        timestamp__date__gte=start_date,
        timestamp__date__lte=end_date,
    )
    msg_qs = ContactMessage.objects.filter(
        portfolio__user=user,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
    )

    if selected_portfolio_id and selected_portfolio_id.isdigit():
        events_qs = events_qs.filter(portfolio_id=int(selected_portfolio_id))
        msg_qs = msg_qs.filter(portfolio_id=int(selected_portfolio_id))

    views_qs = events_qs.filter(event_type='view')
    total_views = views_qs.count()
    unique_visitors = views_qs.exclude(visitor_id='').values('visitor_id').distinct().count()
    resume_downloads = events_qs.filter(event_type='resume_download').count()
    contact_messages_count = msg_qs.count()

    # Most viewed portfolio overall in filtered window
    top_portfolio_row = (
        views_qs.values('portfolio__id', 'portfolio__portfolio_title', 'portfolio__slug')
        .annotate(view_count=Count('id'))
        .order_by('-view_count')
        .first()
    )

    # Trend series (daily / weekly / monthly)
    if granularity == 'weekly':
        trend_rows = (
            views_qs.annotate(bucket=TruncWeek('timestamp'))
            .values('bucket')
            .annotate(count=Count('id'))
            .order_by('bucket')
        )
        trend_labels = [r['bucket'].strftime('%b %d') for r in trend_rows if r['bucket']]
        trend_values = [r['count'] for r in trend_rows if r['bucket']]
    elif granularity == 'monthly':
        trend_rows = (
            views_qs.annotate(bucket=TruncMonth('timestamp'))
            .values('bucket')
            .annotate(count=Count('id'))
            .order_by('bucket')
        )
        trend_labels = [r['bucket'].strftime('%b %Y') for r in trend_rows if r['bucket']]
        trend_values = [r['count'] for r in trend_rows if r['bucket']]
    else:
        granularity = 'daily'
        daily_rows = (
            views_qs.annotate(bucket=TruncDate('timestamp'))
            .values('bucket')
            .annotate(count=Count('id'))
            .order_by('bucket')
        )
        by_day = {r['bucket']: r['count'] for r in daily_rows}
        span_days = min(90, (end_date - start_date).days + 1)
        trend_labels = []
        trend_values = []
        for offset in range(span_days):
            d = start_date + timedelta(days=offset)
            trend_labels.append(d.strftime('%b %d'))
            trend_values.append(by_day.get(d, 0))

    # Device breakdown
    device_rows = views_qs.values('device_category').annotate(count=Count('id')).order_by('device_category')
    device_map = {'desktop': 0, 'tablet': 0, 'mobile': 0, 'other': 0}
    for row in device_rows:
        cat = row['device_category']
        if cat in device_map:
            device_map[cat] = row['count']

    # Per-portfolio summary table
    portfolio_breakdown = (
        portfolios.annotate(
            views_count=Count(
                'analytics_events',
                filter=Q(
                    analytics_events__event_type='view',
                    analytics_events__timestamp__date__gte=start_date,
                    analytics_events__timestamp__date__lte=end_date,
                ),
            ),
            downloads_count=Count(
                'analytics_events',
                filter=Q(
                    analytics_events__event_type='resume_download',
                    analytics_events__timestamp__date__gte=start_date,
                    analytics_events__timestamp__date__lte=end_date,
                ),
            ),
        )
        .order_by('-views_count', '-updated_at')
    )

    return render(
        request,
        'builder/analytics.html',
        {
            'portfolios': portfolios,
            'selected_portfolio_id': selected_portfolio_id,
            'range_key': range_key,
            'granularity': granularity,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'total_views': total_views,
            'unique_visitors': unique_visitors,
            'resume_downloads': resume_downloads,
            'contact_messages_count': contact_messages_count,
            'top_portfolio': top_portfolio_row,
            'portfolio_breakdown': portfolio_breakdown,
            'trend_labels_json': json.dumps(trend_labels),
            'trend_values_json': json.dumps(trend_values),
            'device_values_json': json.dumps([
                device_map['desktop'],
                device_map['tablet'],
                device_map['mobile'],
                device_map['other'],
            ]),
        },
    )


@login_required
def message_list_view(request):
    messages_qs = ContactMessage.objects.filter(portfolio__user=request.user).select_related('portfolio')
    filter_status = request.GET.get('status', '')
    if filter_status == 'unread':
        messages_qs = messages_qs.filter(is_read=False)
    elif filter_status == 'read':
        messages_qs = messages_qs.filter(is_read=True)

    if request.method == 'POST':
        action = request.POST.get('action')
        msg_id = request.POST.get('message_id')
        msg_obj = get_object_or_404(ContactMessage, pk=msg_id, portfolio__user=request.user)
        if action == 'toggle_read':
            msg_obj.is_read = not msg_obj.is_read
            msg_obj.save(update_fields=['is_read'])
        elif action == 'delete':
            msg_obj.delete()
            messages.success(request, 'Message deleted.')
        return redirect('builder:message_list')

    return render(
        request,
        'builder/messages.html',
        {
            'contact_messages': messages_qs,
            'filter_status': filter_status,
        },
    )
