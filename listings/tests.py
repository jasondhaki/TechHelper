from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Listing


def make_listing(title="Backend developer", **kwargs):
    fields = {"company": "Acme", "location": "Remote", "description": "Build things.", "apply_url": "https://a.example"}
    return Listing(title=title, **(fields | kwargs))


class ListingTests(TestCase):
    def test_list_and_detail_hide_closed_listings(self):
        today = timezone.localdate()
        cases = [
            ("No deadline", {}, True),
            ("Due today", {"deadline": today}, True),
            ("Expired", {"deadline": today - timedelta(days=1)}, False),
            ("Inactive", {"is_active": False}, False),
        ]
        # Even staff get a 404: they manage listings in the admin.
        self.client.force_login(User.objects.create_user("staff", is_staff=True))
        for title, fields, visible in cases:
            with self.subTest(title):
                listing = make_listing(title, **fields)
                listing.save()
                page = self.client.get(reverse("listings:list"))
                self.assertEqual(title in page.content.decode(), visible)
                self.assertEqual(self.client.get(listing.get_absolute_url()).status_code, 200 if visible else 404)

    def test_kind_filter(self):
        make_listing("Senior role").save()
        make_listing("Summer role", kind="internship").save()
        url = reverse("listings:list")
        page = self.client.get(url, {"kind": "internship"})
        self.assertContains(page, "Summer role")
        self.assertNotContains(page, "Senior role")
        page = self.client.get(url, {"kind": "nonsense"})
        self.assertContains(page, "Summer role")
        self.assertContains(page, "Senior role")

    def test_pagination_keeps_the_filter(self):
        Listing.objects.bulk_create(make_listing(f"Role {n}") for n in range(21))
        page = self.client.get(reverse("listings:list"), {"kind": "job"})
        self.assertEqual(len(page.context["page_obj"]), 20)
        self.assertContains(page, "?kind=job&amp;page=2")
        self.assertEqual(len(self.client.get(reverse("listings:list"), {"page": 2}).context["page_obj"]), 1)

    def test_empty_state(self):
        self.assertContains(self.client.get(reverse("listings:list")), "No open listings right now.")
        make_listing().save()
        page = self.client.get(reverse("listings:list"), {"kind": "internship"})
        self.assertContains(page, "No open listings right now.")
        self.assertContains(page, "Show all listings")

    def test_detail_escapes_text_and_protects_the_link(self):
        listing = make_listing(description="<script>alert(1)</script>")
        listing.save()
        page = self.client.get(listing.get_absolute_url())
        self.assertNotContains(page, "<script>alert(1)</script>")
        self.assertContains(page, 'rel="noopener noreferrer nofollow"')

    def test_apply_url_accepts_only_web_links(self):
        make_listing().full_clean()
        for url in ["javascript:alert(1)", "ftp://a.example/file"]:
            with self.subTest(url), self.assertRaises(ValidationError) as caught:
                make_listing(apply_url=url).full_clean()
            self.assertEqual(list(caught.exception.error_dict), ["apply_url"])
