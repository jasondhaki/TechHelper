from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

PERMISSIONS = {
    # No "change user": it would let moderators reset an administrator's password.
    "accounts": ["view_user"],
    "questions": ["view_question", "delete_question", "view_solution", "delete_solution"],
    "listings": ["add_listing", "change_listing", "delete_listing", "view_listing"],
    "points": ["view_pointrequest", "change_pointrequest", "view_pointtransaction"],
    "assistant": ["view_chatsession"],
}


class Command(BaseCommand):
    help = "Create or update the Moderators group. Safe to run again."

    @transaction.atomic
    def handle(self, *args, **options):
        found = []
        for app_label, codenames in PERMISSIONS.items():
            for codename in codenames:
                try:
                    found.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
                except Permission.DoesNotExist:
                    raise CommandError(f"Permission {app_label}.{codename} is missing. Run migrate first.") from None
        group, _ = Group.objects.get_or_create(name="Moderators")
        group.permissions.set(found)  # also removes any others
        self.stdout.write(self.style.SUCCESS(f"Moderators group has {len(found)} permissions."))
