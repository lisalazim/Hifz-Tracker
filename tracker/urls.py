from django.urls import path

from . import views

app_name = "tracker"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/<int:pk>/sessions/new/", views.session_create, name="session_create"),
]
