from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Event, EventEdit, User


class EventEditTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user("member@example.com")
        self.admin = User.objects.create_superuser("admin@example.com", "test")
        self.event = Event.objects.create(title="Dinner", location="Home", category="other",
                                          start=timezone.now() + timedelta(days=2), status="approved")
        self.url = reverse("propose_edit", args=[self.event.pk])
        self.review = reverse("moderate")
        self.client.force_login(self.member)

    def propose(self, **changes):
        version = self.client.get(self.url).context["version"]
        data = {"title": "Dinner", "location": "Home", "duration_hours": 4,
                "start": timezone.localtime(self.event.start).strftime("%Y-%m-%dT%H:%M"),
                "visibility": "public", "version": version}
        return self.client.post(self.url, {**data, **changes})

    def test_member_submits_and_superuser_reviews_differences(self):
        self.propose(location="Cafe", title="Sunday dinner", status="approved")
        edit = EventEdit.objects.get()
        self.assertEqual(set(edit.changes), {"location", "title"})
        self.event.refresh_from_db()
        self.assertEqual(self.event.location, "Home")
        decision = {"edit": edit.pk, "action": "approve"}
        self.assertEqual(self.client.post(self.review, decision).status_code, 403)
        self.client.force_login(self.admin)
        page = self.client.get(self.review)
        for value in ("Current value", "Proposed value", "Home", "Cafe", "Sunday dinner", self.member.email):
            self.assertContains(page, value)
        self.client.post(self.review, decision)
        self.client.post(self.review, {"edit": edit.pk, "action": "reject"})
        self.event.refresh_from_db()
        edit.refresh_from_db()
        self.assertEqual((self.event.title, self.event.location, edit.status), ("Sunday dinner", "Cafe", "approved"))

    def test_conflicting_changes_cannot_overwrite_and_can_be_rejected(self):
        self.propose(location="Cafe")
        self.propose(location="Garden")
        first, second = EventEdit.objects.order_by("pk")
        self.client.force_login(self.admin)
        for edit in (first, second):
            self.client.post(self.review, {"edit": edit.pk, "action": "approve"})
        second.refresh_from_db()
        self.assertEqual(second.status, "pending")
        self.assertContains(self.client.get(self.review), "event changed after submission")
        self.client.post(self.review, {"edit": second.pk, "action": "reject"})
        self.event.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual((self.event.location, second.status), ("Cafe", "rejected"))

    def test_access_and_empty_submission(self):
        self.assertContains(self.propose(), "Change at least one")
        self.assertFalse(EventEdit.objects.exists())
        self.event.visibility = "private"
        self.event.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.event.invited.add(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
