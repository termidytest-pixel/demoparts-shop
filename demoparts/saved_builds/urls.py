from django.urls import path

from demoparts.saved_builds import views

app_name = 'saved_builds'

urlpatterns = [
    path('', views.SavedBuildsView.as_view(), name='list'),
    path('save/', views.SaveBuildView.as_view(), name='save'),
    path('<int:pk>/', views.OpenSavedBuildView.as_view(), name='open'),
    path('<int:pk>/rename/', views.RenameSavedBuildView.as_view(), name='rename'),
    path('<int:pk>/delete/', views.DeleteSavedBuildView.as_view(), name='delete'),
]
