from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.db import transaction
from django.urls import include, path, re_path, reverse_lazy
from django.views.static import serve
from oscar.views.decorators import permissions_required

from demoparts.assistant.views import AssistantView, StartAgainView, SwitchView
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

    # Also with DEBUG off: on the server nobody else serves the product pictures.
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),

    # Not one transaction, unlike our other pages: SQLite would stay locked for
    # the other customers while the model thinks.
    path(
        'help-me-choose/', transaction.non_atomic_requests(AssistantView.as_view()),
        name='assistant'),
    path(
        'help-me-choose/start-again/', StartAgainView.as_view(),
        name='assistant-start-again'),
    path(
        'dashboard/assistant/',
        permissions_required(['is_staff'], login_url=reverse_lazy('dashboard:login'))(
            SwitchView.as_view()),
        name='assistant-switch'),

    path('', include(apps.get_app_config('oscar').urls[0])),
]
