from django.urls import path

from . import views

app_name = "questions"

urlpatterns = [
    path("questions/", views.question_list, name="list"),
    path("questions/new/", views.create, name="create"),
    path("questions/<int:pk>/", views.detail, name="detail"),
    path("questions/<int:pk>/edit/", views.edit, name="edit"),
    path("questions/<int:pk>/delete/", views.delete, name="delete"),
    path("questions/<int:pk>/solutions/", views.solve, name="solve"),
    path("solutions/<int:pk>/edit/", views.solution_edit, name="solution_edit"),
    path("solutions/<int:pk>/delete/", views.solution_delete, name="solution_delete"),
    path("solutions/<int:pk>/accept/", views.accept, name="accept"),
    path("solutions/<int:pk>/upvote/", views.upvote, name="upvote"),
    path("solutions/<int:pk>/remove-upvote/", views.remove_upvote, name="remove_upvote"),
]
