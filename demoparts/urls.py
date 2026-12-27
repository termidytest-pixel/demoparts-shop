from django.apps import apps
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from demoparts.build.views import BuildView

# Without these, Django shows its own bare error pages.
handler403 = 'oscar.views.handler403'
handler404 = 'oscar.views.handler404'
handler500 = 'oscar.views.handler500'

urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),

    # Oscar does not officially support the Django admin; useful for debugging.
    path('admin/', admin.site.urls),

    path('build-your-pc/', BuildView.as_view(), name='build'),
    path('accounts/saved-builds/', include('demoparts.saved_builds.urls')),

    path('', include(apps.get_app_config('oscar').urls[0])),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
