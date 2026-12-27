from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Note


class NoteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ada = User.objects.create_user("ada")
        cls.bob = User.objects.create_user("bob")
        cls.note = Note.objects.create(owner=cls.ada, title="Ada's secret", body="<script>alert(1)</script>")

    def test_guests_are_sent_to_login(self):
        pk = self.note.pk
        for url in [
            reverse("notes:list"),
            reverse("notes:create"),
            reverse("notes:edit", args=[pk]),
            reverse("notes:delete", args=[pk]),
        ]:
            self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_another_users_note_is_404_for_every_action(self):
        self.client.force_login(self.bob)
        for name in ["notes:edit", "notes:delete"]:
            url = reverse(name, args=[self.note.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"title": "Hacked", "body": ""}).status_code, 404)
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, "Ada's secret")

    def test_list_shows_only_own_notes(self):
        self.client.force_login(self.bob)
        page = self.client.get(reverse("notes:list"))
        self.assertNotContains(page, "secret")
        self.assertContains(page, "No notes yet.")
        self.client.force_login(self.ada)
        self.assertContains(self.client.get(reverse("notes:list")), "secret")

    def test_list_is_paginated(self):
        Note.objects.bulk_create(Note(owner=self.bob, title=f"Note {n}") for n in range(21))
        self.client.force_login(self.bob)
        self.assertEqual(len(self.client.get(reverse("notes:list"), {"page": 2}).context["page_obj"]), 1)

    def test_create_ignores_a_posted_owner(self):
        self.client.force_login(self.bob)
        response = self.client.post(reverse("notes:create"), {"title": "Mine", "body": "x", "owner": self.ada.pk})
        self.assertRedirects(response, reverse("notes:list"))
        self.assertEqual(Note.objects.get(title="Mine").owner, self.bob)

    def test_error_keeps_the_users_text(self):
        self.client.force_login(self.bob)
        page = self.client.post(reverse("notes:create"), {"title": "", "body": "Long thoughts"})
        self.assertContains(page, "Long thoughts")
        self.assertContains(page, "This field is required.")

    def test_owner_can_edit(self):
        self.client.force_login(self.ada)
        url = reverse("notes:edit", args=[self.note.pk])
        self.assertNotContains(self.client.get(url), "<script>alert(1)</script>")
        self.assertRedirects(self.client.post(url, {"title": "New", "body": ""}), reverse("notes:list"))
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, "New")

    def test_delete_confirms_on_get_and_deletes_on_post(self):
        self.client.force_login(self.ada)
        url = reverse("notes:delete", args=[self.note.pk])
        self.assertContains(self.client.get(url), "Delete this note?")
        self.assertTrue(Note.objects.exists())
        self.assertRedirects(self.client.post(url), reverse("notes:list"))
        self.assertFalse(Note.objects.exists())
