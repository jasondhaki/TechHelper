from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Q

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "email", "balance", "reputation", "is_active", "is_staff", "date_joined"]
    readonly_fields = ["balance", "reputation"]
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Profile", {"fields": ["bio", "expertise"]}),
        ("Points", {"fields": ["balance", "reputation"]}),
    )
    actions = ["block_users", "unblock_users"]

    def has_delete_permission(self, request, obj=None):
        return False  # deleting would remove points history, so block instead

    # "view" lets moderators block people without being able to edit accounts.
    @admin.action(description="Block selected users", permissions=["view"])
    def block_users(self, request, queryset):
        self.set_active(request, queryset, False)

    @admin.action(description="Unblock selected users", permissions=["view"])
    def unblock_users(self, request, queryset):
        self.set_active(request, queryset, True)

    def set_active(self, request, queryset, is_active):
        protected = Q(is_staff=True) | Q(is_superuser=True)
        # Count first: the update can change which rows a filtered list contains.
        skipped = queryset.filter(protected).count()
        changed = queryset.exclude(protected).update(is_active=is_active)
        word = "Unblocked" if is_active else "Blocked"
        self.message_user(request, f"{word}: {changed}.", messages.SUCCESS)
        if skipped:
            self.message_user(request, f"Staff accounts skipped: {skipped}.", messages.WARNING)
