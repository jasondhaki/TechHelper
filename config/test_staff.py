from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from points.models import PointRequest

User = get_user_model()


class StaffTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user("member")
        self.staff = User.objects.create_user("staff", is_staff=True)
        self.staff.user_permissions.add(Permission.objects.get(codename="change_pointrequest"))
        self.item = PointRequest.objects.create(user=self.member, amount=80, reason="<b>Learning</b>")
        self.approve_url = reverse("staff_approve", args=[self.item.pk])
        self.reject_url = reverse("staff_reject", args=[self.item.pk])

    def balance(self, user):
        return User.objects.get(pk=user.pk).balance

    def test_guest_is_sent_to_login(self):
        self.assertRedirects(self.client.get(reverse("staff")), f"{reverse('accounts:login')}?next=/staff/")

    def test_member_gets_403_and_changes_nothing(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("staff")).status_code, 403)
        self.assertEqual(self.client.post(self.approve_url).status_code, 403)
        self.assertEqual(self.client.post(self.reject_url).status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "pending")

    def test_staff_without_the_permission_cannot_review(self):
        self.client.force_login(User.objects.create_user("helper", is_staff=True))
        page = self.client.get(reverse("staff"))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "Learning")
        self.assertNotContains(page, self.approve_url)
        self.assertEqual(self.client.post(self.approve_url).status_code, 403)
        self.assertEqual(self.client.post(self.reject_url).status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "pending")
        self.assertEqual(self.balance(self.member), 0)

    def test_get_is_not_allowed(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.approve_url).status_code, 405)
        self.assertEqual(self.client.get(self.reject_url).status_code, 405)

    def test_dashboard_lists_pending_requests(self):
        self.client.force_login(self.staff)
        page = self.client.get(reverse("staff"))
        self.assertEqual(page.context["user_count"], 2)
        self.assertContains(page, "&lt;b&gt;Learning&lt;/b&gt;")
        self.assertContains(page, self.approve_url)

    def test_approving_twice_pays_once(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.post(self.approve_url, follow=True), "member received 80 points")
        self.assertContains(self.client.post(self.approve_url, follow=True), "already reviewed")
        self.assertEqual(self.balance(self.member), 80)
        self.assertEqual(self.member.point_transactions.count(), 1)

    def test_reject_pays_nothing(self):
        self.client.force_login(self.staff)
        self.client.post(self.reject_url)
        self.item.refresh_from_db()
        self.assertEqual((self.item.status, self.item.reviewed_by), ("rejected", self.staff))
        self.assertEqual(self.balance(self.member), 0)

    def test_own_request_has_no_buttons_and_is_refused(self):
        own = PointRequest.objects.create(user=self.staff, amount=10, reason="Me")
        self.client.force_login(self.staff)
        url = reverse("staff_approve", args=[own.pk])
        self.assertNotContains(self.client.get(reverse("staff")), url)
        self.client.post(url)
        self.assertEqual(self.balance(self.staff), 0)
