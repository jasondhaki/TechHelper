from django.contrib import admin

from .models import Question, Solution


class ViewAndDeleteAdmin(admin.ModelAdmin):
    """Staff can remove content, but not write or change it for someone else."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Question)
class QuestionAdmin(ViewAndDeleteAdmin):
    list_display = ["title", "author", "language", "created_at"]
    list_filter = ["language", "created_at"]
    list_select_related = ["author"]
    search_fields = ["title", "body", "author__username"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Solution)
class SolutionAdmin(ViewAndDeleteAdmin):
    list_display = ["question", "author", "is_accepted", "created_at"]
    list_filter = ["is_accepted", "question__language"]
    list_select_related = ["question", "author"]
    search_fields = ["body", "question__title", "author__username"]
    readonly_fields = ["is_accepted", "created_at"]
