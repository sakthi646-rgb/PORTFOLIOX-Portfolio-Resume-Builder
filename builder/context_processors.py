from django.conf import settings


def brand_context(request):
    """Expose configurable brand metadata and navigation helpers to all templates."""
    unread_messages_count = 0
    if request.user.is_authenticated:
        from .models import ContactMessage
        unread_messages_count = ContactMessage.objects.filter(
            portfolio__user=request.user,
            is_read=False,
        ).count()
    return {
        'BRAND_NAME': getattr(settings, 'BRAND_NAME', 'PORTFOLIOX'),
        'unread_messages_count': unread_messages_count,
    }
