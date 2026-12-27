from django.urls import path

from . import views

app_name = "points"

urlpatterns = [
    path("", views.history, name="history"),
    path("request/", views.request_points, name="request"),
]
