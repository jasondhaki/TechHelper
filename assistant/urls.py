from django.urls import path

from . import views

app_name = "assistant"

urlpatterns = [
    path("", views.session_list, name="list"),
    path("<int:pk>/", views.chat, name="chat"),
    path("<int:pk>/end/", views.end, name="end"),
]
