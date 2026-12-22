from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView

from .api_views import build_portfolio_render_context
from .forms import ContactMessageForm
from .models import Analytics, ContactMessage, Portfolio, PortfolioTemplate, Resume, TemplateFavorite
from .resume_generator import generate_resume_pdf_bytes
from .template_catalog import (
    PORTFOLIO_TEMPLATES,
    RESUME_TEMPLATES,
    build_sample_portfolio_context,
    build_sample_resume_object,
    ensure_default_templates,
    get_adjacent_templates,
    get_template_meta,
)
from .utils import build_anonymous_visitor_id, detect_device_category


def _get_favorite_identifiers(user):
    if not user or not user.is_authenticated:
        return set()
    return set(
        TemplateFavorite.objects.filter(user=user).values_list('template__identifier', flat=True)
    )


class LandingPageView(TemplateView):
    template_name = 'builder/landing.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ensure_default_templates()
        ctx['portfolio_templates'] = PORTFOLIO_TEMPLATES
        ctx['recommended_3d_templates'] = [t for t in PORTFOLIO_TEMPLATES if t.get('is_3d')][:6]
        ctx['resume_templates'] = RESUME_TEMPLATES
        ctx['sample_preview'] = build_sample_portfolio_context('liquid-blood')
        ctx['favorite_identifiers'] = _get_favorite_identifiers(self.request.user)
        ctx['contact_submitted'] = self.request.GET.get('contact') == 'sent'
        return ctx

    def post(self, request, *args, **kwargs):
        # Functional landing page contact section
        name = (request.POST.get('name') or '').strip()
        email = (request.POST.get('email') or '').strip()
        message_text = (request.POST.get('message') or '').strip()
        if not (name and email and message_text):
            messages.error(request, 'Please fill in your name, email, and message.')
            return redirect('/#contact')
        messages.success(
            request,
            f'Thank you, {name}! Your inquiry has been received. Create an account to launch your portfolio today.',
        )
        return redirect('/?contact=sent#contact')


def template_gallery_view(request):
    ensure_default_templates()
    user_portfolios = []
    if request.user.is_authenticated:
        user_portfolios = list(Portfolio.objects.filter(user=request.user).select_related('selected_template'))
    return render(
        request,
        'builder/template_gallery.html',
        {
            'portfolio_templates': PORTFOLIO_TEMPLATES,
            'resume_templates': RESUME_TEMPLATES,
            'favorite_identifiers': _get_favorite_identifiers(request.user),
            'user_portfolios': user_portfolios,
        },
    )


def template_sample_preview_view(request, identifier):
    ensure_default_templates()
    valid_ids = {t['identifier'] for t in PORTFOLIO_TEMPLATES}
    if identifier not in valid_ids:
        raise Http404('Template not found.')
    ctx = build_sample_portfolio_context(identifier)
    prev_tpl, next_tpl = get_adjacent_templates(identifier)
    ctx['prev_template'] = prev_tpl
    ctx['next_template'] = next_tpl
    ctx['all_templates'] = PORTFOLIO_TEMPLATES
    ctx['is_favorited'] = identifier in _get_favorite_identifiers(request.user)
    if request.user.is_authenticated:
        ctx['user_portfolios'] = list(Portfolio.objects.filter(user=request.user))
    return render(request, 'portfolios/public_portfolio.html', ctx)


def template_sample_resume_view(request, identifier):
    """Generate a real A4 ReportLab PDF from the isolated sample portfolio data."""
    valid_ids = {t['identifier'] for t in PORTFOLIO_TEMPLATES}
    if identifier not in valid_ids:
        raise Http404('Template not found.')
    sample_resume = build_sample_resume_object(identifier)
    pdf_bytes = generate_resume_pdf_bytes(sample_resume)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="sakthi-sample-{identifier}-resume.pdf"'
    return response


@login_required
def use_template_view(request, identifier):
    """
    Functional template selection:
    Applies the chosen template to the user's selected/existing portfolio (preserving all MySQL content),
    or creates a new portfolio populated from their account profile if none exists yet,
    then opens the split-screen live editor.
    """
    ensure_default_templates()
    valid_ids = {t['identifier'] for t in PORTFOLIO_TEMPLATES}
    if identifier not in valid_ids:
        raise Http404('Template not found.')

    tpl_obj = get_object_or_404(PortfolioTemplate, identifier=identifier, is_active=True)
    meta = get_template_meta(identifier)

    portfolio_id = request.POST.get('portfolio_id') or request.GET.get('portfolio')
    user_qs = Portfolio.objects.filter(user=request.user)
    portfolio = None
    if portfolio_id and str(portfolio_id).isdigit():
        portfolio = user_qs.filter(pk=int(portfolio_id)).first()
    if portfolio is None:
        portfolio = user_qs.first()

    if portfolio is None:
        display_name = request.user.get_full_name() or request.user.username
        portfolio = Portfolio(
            user=request.user,
            portfolio_title=f'{display_name} Portfolio',
            full_name=display_name,
            professional_title='Developer & Creator',
            email=request.user.email or '',
            selected_template=tpl_obj,
            primary_color=meta['default_primary'],
            secondary_color=meta['default_secondary'],
            current_step=1,
            completed_steps=[1],
        )
        portfolio.save()
        messages.success(
            request,
            f'Created your portfolio with "{tpl_obj.name}". Add your skills, education, and projects or customize live below!',
        )
    else:
        portfolio.selected_template = tpl_obj
        # Apply template palette only if user still has one of the generic initial defaults
        if portfolio.primary_color in ('#7C3AED', '#2563EB', '#00E5FF', '#B00000', '#8B0000'):
            portfolio.primary_color = meta['default_primary']
        if portfolio.secondary_color in ('#06B6D4', '#0F172A', '#8257FF', '#FF1428'):
            portfolio.secondary_color = meta['default_secondary']
        portfolio.save()
        portfolio.ensure_default_sections()
        messages.success(
            request,
            f'Switched "{portfolio.portfolio_title}" to "{tpl_obj.name}" while preserving all saved content.',
        )

    return redirect('builder:portfolio_editor', pk=portfolio.pk)


def public_portfolio_view(request, slug):
    """
    Public shareable portfolio page.
    Draft portfolios (is_published=False) remain strictly private (404).
    Owner previews via /p/<slug>/ do not record analytics events.
    """
    portfolio = get_object_or_404(Portfolio, slug=slug)
    if not portfolio.is_published:
        raise Http404('This portfolio is private or has not been published yet.')

    is_owner = request.user.is_authenticated and request.user == portfolio.user
    if not is_owner:
        Analytics.objects.create(
            portfolio=portfolio,
            event_type='view',
            visitor_id=build_anonymous_visitor_id(request),
            device_category=detect_device_category(request.META.get('HTTP_USER_AGENT', '')),
        )

    contact_form = ContactMessageForm()
    if request.method == 'POST':
        if not portfolio.show_contact_form:
            raise Http404('Contact form is disabled for this portfolio.')
        contact_form = ContactMessageForm(request.POST)
        if contact_form.is_valid():
            msg = contact_form.save(commit=False)
            msg.portfolio = portfolio
            msg.save()
            if not is_owner:
                Analytics.objects.create(
                    portfolio=portfolio,
                    event_type='contact_submit',
                    visitor_id=build_anonymous_visitor_id(request),
                    device_category=detect_device_category(request.META.get('HTTP_USER_AGENT', '')),
                )
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'status': 'ok', 'message': 'Message sent successfully!'})
            messages.success(request, 'Your message has been sent to the portfolio owner.')
            return redirect('builder:public_portfolio', slug=portfolio.slug)
        elif request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'errors': contact_form.errors}, status=400)

    ctx = build_portfolio_render_context(portfolio, request=request, is_preview=False)
    ctx['contact_form'] = contact_form
    ctx['is_owner'] = is_owner
    return render(request, 'portfolios/public_portfolio.html', ctx)


def public_portfolio_resume_download(request, slug):
    """Download published portfolio's primary resume PDF (with tracking for non-owners)."""
    portfolio = get_object_or_404(Portfolio, slug=slug)
    if not portfolio.is_published or not portfolio.allow_resume_download:
        raise Http404('Resume download is unavailable for this portfolio.')

    resume = portfolio.resumes.first()
    if resume is None:
        resume = Resume(
            portfolio=portfolio,
            title=f'{portfolio.full_name} Resume',
            selected_template='ats-friendly',
            accent_color=portfolio.primary_color or '#1E293B',
        )

    is_owner = request.user.is_authenticated and request.user == portfolio.user
    if not is_owner:
        Analytics.objects.create(
            portfolio=portfolio,
            event_type='resume_download',
            visitor_id=build_anonymous_visitor_id(request),
            device_category=detect_device_category(request.META.get('HTTP_USER_AGENT', '')),
        )

    pdf_bytes = generate_resume_pdf_bytes(resume)
    filename = f'{portfolio.slug}-resume.pdf'
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
