"""Fill an empty live site with clearly labelled sample content.

Unlike seed_demo, nobody can log in to the accounts it makes: they have no password.
To remove everything, delete the sample_ users and the "(sample)" listings in the admin.
"""

from django.conf import settings
from django.core.management.base import CommandError
from django.db import transaction

from accounts.models import User
from listings.models import Listing
from points.models import PointTransaction
from points.services import add_points

from .seed_demo import MEMBERS
from .seed_demo import Command as SeedDemo


class Command(SeedDemo):
    help = "Add sample questions, solutions and listings. Safe for a live site."

    @transaction.atomic
    def handle(self, *args, **options):
        names = {demo: demo.replace("demo_", "sample_") for demo in MEMBERS}
        if User.objects.filter(username__in=names.values()).exists():
            raise CommandError("Sample users already exist. Nothing was added.")

        users = {}
        for demo, name in names.items():
            _, expertise = MEMBERS[demo]
            # password=None makes an account that can't log in.
            users[demo] = User.objects.create_user(
                name, password=None, bio="Sample account made by the TechHelper team.", expertise=expertise
            )
            add_points(users[demo], settings.SIGNUP_BONUS, PointTransaction.Kind.SIGNUP)

        self.create_questions(users)
        self.create_listings(users["demo_chloe"])
        for listing in Listing.objects.filter(posted_by=users["demo_chloe"]):
            listing.title += " (sample)"
            listing.description = f"This is a sample listing, not a real vacancy.\n\n{listing.description}"
            listing.save()
        self.stdout.write(self.style.SUCCESS("Sample content added."))
