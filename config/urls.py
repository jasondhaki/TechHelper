from django.contrib import admin
from django.urls import include, path

from . import views

admin.site.site_header = "TechHelper admin"
admin.site.site_title = "TechHelper admin"

urlpatterns = [
    path("", views.home, name="home"),
    path("", include("accounts.urls")),
    path("", include("questions.urls")),
    path("points/", include("points.urls")),
    path("notes/", include("notes.urls")),
    path("listings/", include("listings.urls")),
    path("ai/", include("assistant.urls")),
    path("staff/", views.staff, name="staff"),
    path("staff/requests/<int:pk>/approve/", views.staff_approve, name="staff_approve"),
    path("staff/requests/<int:pk>/reject/", views.staff_reject, name="staff_reject"),
    path("admin/", admin.site.urls),
]
