"""
URL configuration for portfolio_site project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = f'{settings.BRAND_NAME} Administration'
admin.site.site_title = f'{settings.BRAND_NAME} Admin Portal'
admin.site.index_title = f'Welcome to {settings.BRAND_NAME} Management'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('builder.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
