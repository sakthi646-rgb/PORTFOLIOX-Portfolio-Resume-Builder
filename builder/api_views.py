import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Portfolio, PortfolioSection, PortfolioTemplate, Skill, TemplateFavorite
from .template_catalog import ensure_default_templates, get_template_meta
from .utils import validate_hex_color, validate_safe_url


def _get_owned_portfolio(request, pk):
    return get_object_or_404(Portfolio, pk=pk, user=request.user)


def build_portfolio_render_context(portfolio, request=None, is_preview=False):
    sections = list(portfolio.sections.all().order_by('display_order', 'id'))
    template_id = portfolio.get_template_identifier()
    return {
        'portfolio': portfolio,
        'template_id': template_id,
        'template_meta': get_template_meta(template_id),
        'skills': list(portfolio.skills.all()),
        'educations': list(portfolio.educations.all()),
        'experiences': list(portfolio.experiences.all()),
        'projects': list(portfolio.projects.all()),
        'certifications': list(portfolio.certifications.all()),
        'achievements': list(portfolio.achievements.all()),
        'sections': sections,
        'is_preview': is_preview,
        'is_sample_preview': False,
    }


@login_required
@require_POST
def autosave_portfolio_api(request, pk):
    """Autosave live editor fields and return refreshed preview HTML."""
    portfolio = _get_owned_portfolio(request, pk)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)

    errors = {}
    simple_fields = [
        'portfolio_title',
        'full_name',
        'professional_title',
        'biography',
        'email',
        'phone_number',
        'location',
    ]
    for field in simple_fields:
        if field in payload:
            val = (payload[field] or '').strip()
            if field in ('portfolio_title', 'full_name') and not val:
                errors[field] = 'This field is required.'
            else:
                setattr(portfolio, field, val)

    for url_field in ('github_url', 'linkedin_url', 'personal_website'):
        if url_field in payload:
            val = (payload[url_field] or '').strip()
            try:
                validate_safe_url(val)
                setattr(portfolio, url_field, val)
            except ValidationError as exc:
                errors[url_field] = exc.messages[0]

    for color_field in ('primary_color', 'secondary_color'):
        if color_field in payload:
            val = (payload[color_field] or '').strip()
            try:
                setattr(portfolio, color_field, validate_hex_color(val))
            except ValidationError as exc:
                errors[color_field] = exc.messages[0]

    for bool_field in (
        'is_published',
        'show_email_public',
        'show_phone_public',
        'allow_resume_download',
        'show_contact_form',
    ):
        if bool_field in payload:
            setattr(portfolio, bool_field, bool(payload[bool_field]))

    if 'selected_template' in payload:
        tpl_val = payload['selected_template']
        if tpl_val:
            tpl = PortfolioTemplate.objects.filter(
                is_active=True,
                identifier=str(tpl_val),
            ).first() or PortfolioTemplate.objects.filter(is_active=True, pk=tpl_val).first() if str(tpl_val).isdigit() else PortfolioTemplate.objects.filter(is_active=True, identifier=str(tpl_val)).first()
            if tpl:
                portfolio.selected_template = tpl

    if errors:
        return JsonResponse({'status': 'error', 'errors': errors}, status=400)

    portfolio.save()
    ctx = build_portfolio_render_context(portfolio, request=request, is_preview=True)
    preview_html = render_to_string('portfolios/portfolio_render_fragment.html', ctx, request=request)
    return JsonResponse({
        'status': 'saved',
        'updated_at': timezone.localtime(portfolio.updated_at).strftime('%I:%M:%S %p'),
        'completion': portfolio.completion_percentage,
        'preview_html': preview_html,
    })


@login_required
@require_POST
def reorder_sections_api(request, pk):
    """Persist drag-and-drop section order and visibility toggles."""
    portfolio = _get_owned_portfolio(request, pk)
    try:
        payload = json.loads(request.body.decode('utf-8'))
        items = payload.get('sections', [])
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)

    if not isinstance(items, list):
        return JsonResponse({'status': 'error', 'message': 'Sections must be a list.'}, status=400)

    existing = {s.section_name: s for s in portfolio.sections.all()}
    for idx, entry in enumerate(items, start=1):
        name = entry.get('section_name')
        if name in existing:
            sec = existing[name]
            sec.display_order = idx
            if 'is_visible' in entry:
                sec.is_visible = bool(entry['is_visible'])
            sec.save(update_fields=['display_order', 'is_visible'])

    ctx = build_portfolio_render_context(portfolio, request=request, is_preview=True)
    preview_html = render_to_string('portfolios/portfolio_render_fragment.html', ctx, request=request)
    return JsonResponse({'status': 'saved', 'preview_html': preview_html})


@login_required
@require_POST
def reset_customization_api(request, pk):
    """Reset template, colors, and section layout back to clean defaults."""
    portfolio = _get_owned_portfolio(request, pk)
    default_tpl = PortfolioTemplate.objects.filter(identifier='minimal-professional', is_active=True).first()
    portfolio.selected_template = default_tpl
    portfolio.primary_color = '#B00000'
    portfolio.secondary_color = '#FF1428'
    portfolio.save()

    default_order = [
        'about', 'skills', 'experience', 'projects',
        'education', 'certifications', 'achievements', 'contact',
    ]
    for idx, name in enumerate(default_order, start=1):
        PortfolioSection.objects.update_or_create(
            portfolio=portfolio,
            section_name=name,
            defaults={'display_order': idx, 'is_visible': True},
        )

    ctx = build_portfolio_render_context(portfolio, request=request, is_preview=True)
    preview_html = render_to_string('portfolios/portfolio_render_fragment.html', ctx, request=request)
    return JsonResponse({
        'status': 'reset',
        'primary_color': portfolio.primary_color,
        'secondary_color': portfolio.secondary_color,
        'selected_template': default_tpl.identifier if default_tpl else 'minimal-professional',
        'preview_html': preview_html,
    })


@login_required
@require_POST
def reorder_skills_api(request, pk):
    """Persist skill ordering."""
    portfolio = _get_owned_portfolio(request, pk)
    try:
        payload = json.loads(request.body.decode('utf-8'))
        skill_ids = payload.get('skill_ids', [])
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid payload.'}, status=400)

    skills_map = {sk.id: sk for sk in Skill.objects.filter(portfolio=portfolio)}
    for idx, sid in enumerate(skill_ids, start=1):
        if sid in skills_map:
            sk = skills_map[sid]
            sk.display_order = idx
            sk.save(update_fields=['display_order'])

    return JsonResponse({'status': 'saved'})


@require_POST
def toggle_favorite_template_api(request, identifier):
    """Toggle a template in the authenticated user's MySQL favorites."""
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'auth_required', 'message': 'Sign in to save favorites.'}, status=401)
    ensure_default_templates()
    tpl = get_object_or_404(PortfolioTemplate, identifier=identifier, is_active=True)
    fav, created = TemplateFavorite.objects.get_or_create(user=request.user, template=tpl)
    if not created:
        fav.delete()
        favorited = False
    else:
        favorited = True
    return JsonResponse({'status': 'ok', 'favorited': favorited, 'identifier': identifier})
