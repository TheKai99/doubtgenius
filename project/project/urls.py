# project/urls.py
# Root URL config — connects project to app urls

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django admin panel
    path('admin/', admin.site.urls),

    # All app URLs — include everything from app/urls.py
    path('', include('app.urls')),
]

# Serve media files during development
# (profile pictures, uploads etc.)
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )