from django.contrib import admin, messages

from .models import Listing


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ["title", "company", "kind", "location", "deadline", "is_active"]
    list_filter = ["is_active", "kind", "deadline"]
    search_fields = ["title", "company", "location"]
    readonly_fields = ["posted_by", "created_at"]
    actions = ["close_listings"]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.posted_by = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Close selected listings", permissions=["change"])
    def close_listings(self, request, queryset):
        closed = queryset.update(is_active=False)
        self.message_user(request, f"Listings closed: {closed}.", messages.SUCCESS)
