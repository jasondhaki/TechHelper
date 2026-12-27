from django.contrib import admin, messages

from .models import PointRequest, PointTransaction
from .services import PointsError, approve_request, reject_request


@admin.register(PointRequest)
class PointRequestAdmin(admin.ModelAdmin):
    list_display = ["user", "amount", "status", "created_at", "reviewed_by"]
    list_filter = ["status"]
    list_select_related = ["user", "reviewed_by"]
    search_fields = ["user__username", "reason"]
    readonly_fields = [
        "user", "amount", "reason", "status", "created_at", "reviewed_by", "reviewed_at", "admin_note",
    ]
    actions = ["approve_requests", "reject_requests"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        # Allowed for the list, so the actions work. Refused for a single request, which
        # removes its Save button: saving could put an approved request back to pending.
        return obj is None and super().has_change_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Approve selected requests", permissions=["change"])
    def approve_requests(self, request, queryset):
        self.review(request, queryset, approve_request, "Approved")

    @admin.action(description="Reject selected requests", permissions=["change"])
    def reject_requests(self, request, queryset):
        self.review(request, queryset, reject_request, "Rejected")

    def review(self, request, queryset, service, word):
        done = 0
        for point_request in queryset:
            try:
                service(point_request, request.user)
                done += 1
            except PointsError as error:
                self.message_user(request, f"{point_request.user}: {error}", messages.ERROR)
        if done:
            self.message_user(request, f"{word}: {done}.", messages.SUCCESS)


@admin.register(PointTransaction)
class PointTransactionAdmin(admin.ModelAdmin):
    """Read-only for everyone, including superusers."""

    list_display = ["user", "amount", "kind", "note", "created_at"]
    list_filter = ["kind", "created_at"]
    list_select_related = ["user"]
    search_fields = ["user__username", "note"]
    readonly_fields = ["created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
