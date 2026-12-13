from datetime import datetime, timedelta
from unittest.mock import patch
from django.contrib import admin
from django.core import mail
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Event, User


class CalendarVisibilityTests(TestCase):
    def test_calendar_respects_private_event_access_and_approval(self):
        owner = User.objects.create_user("owner@example.com")
        invitee = User.objects.create_user("invitee@example.com")
        player = User.objects.create_user("player@example.com")
        outsider = User.objects.create_user("outsider@example.com")
        admin = User.objects.create_superuser("admin@example.com", "test")
        for month, year in [(12, 2026), (1, 2027)]:
            start = timezone.make_aware(datetime(year, month, 20, 21))
            public = Event.objects.create(title="Public event", category="other", start=start, status="approved", author=owner)
            private = Event.objects.create(title="Private event", category="other", start=start, status="approved", visibility="private", author=owner)
            private.invited.add(invitee)
            private.players.add(player, owner)
            Event.objects.create(title="Pending event", category="other", start=start, visibility="private", author=owner)
            Event.objects.create(title="Rejected event", category="other", start=start, status="rejected", author=owner)
            for user in [None, outsider, owner, invitee, player, admin]:
                with self.subTest(month=month, user=user):
                    self.client.logout()
                    if user:
                        self.client.force_login(user)
                    with patch("eventi.views.timezone.now", return_value=timezone.make_aware(datetime(2026, 12, 1))):
                        response = self.client.get(reverse("home"), {"month": f"{year}-{month:02}"})
                    entries = [event.pk for _, events in response.context["days"] for event in events]
                    expected = [public.pk, private.pk] if user in [owner, invitee, player, admin] else [public.pk]
                    self.assertCountEqual(entries, expected)
                    self.assertEqual(len(entries), len(set(entries)))
                    upcoming_events = list(response.context["events"])
                    self.assertIn(public, upcoming_events)
                    self.assertEqual(private in upcoming_events, private.pk in expected)
                    self.assertTrue(all(event.status == "approved" for event in upcoming_events))
                    self.assertEqual(len(upcoming_events), len({event.pk for event in upcoming_events}))
                    self.assertNotContains(response, "My events &amp; invitations")
                    if private.pk in entries:
                        self.assertEqual(self.client.get(reverse("detail", args=[private.pk])).status_code, 200)


class ModerationTests(TestCase):
    def test_registration_proposal_and_moderation(self):
        category = reverse("category", args=["games-room"])
        propose = reverse("propose", args=["games-room"])
        self.assertRedirects(self.client.get(propose), reverse("login") + "?next=" + propose)
        self.client.post(reverse("register"), {"first_name": "Alex", "last_name": "Hill", "email": "AMICI@example.com", "password1": "UnaSerata!2026", "password2": "UnaSerata!2026"})
        user = User.objects.get(email="amici@example.com")
        self.assertTrue(mail.outbox[-1].body.startswith("Hi Alex,"))
        self.client.post(reverse("logout"))
        self.client.post(reverse("login"), {"username": "AMICI@example.com", "password": "UnaSerata!2026"})
        self.client.post(propose, {"title": "Tombola", "start": (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"), "location": "Casa", "visibility": "public", "duration_hours": 4, "buy_in": 20, "euros": "10", "variant": "texan", "cashout": "cash", "status": "approved"})
        event = Event.objects.get(author=user)
        self.assertEqual(event.status, Event.Status.PENDING)
        self.assertNotContains(self.client.get(category), event.title)
        self.client.logout()
        self.assertNotContains(self.client.get("/"), event.title)
        self.assertEqual(self.client.get(reverse("detail", args=[event.pk])).status_code, 404)
        admin_url = reverse("admin:eventi_event_changelist")
        self.client.force_login(user)
        user.is_staff = True
        user.save()
        self.assertEqual(self.client.get(admin_url).status_code, 403)
        self.client.force_login(User.objects.create_superuser("admin@example.com", "test"))
        for action, visible in [("approve", True), ("reject", False)]:
            Event.objects.filter(pk=event.pk).update(status=Event.Status.PENDING)
            mail.outbox.clear()
            self.client.post(admin_url, {"action": action, "_selected_action": [event.pk]})
            self.assertEqual([message.to for message in mail.outbox], [[user.email]])
            for url in ["/", category]:
                self.assertEqual(event.title in self.client.get(url).content.decode(), visible)
            self.assertNotContains(self.client.get(reverse("category", args=["other"])), event.title)

class EventNotificationTests(TestCase):
    def test_creation_recipients_and_admin_status_changes(self):
        owner = User.objects.create_superuser("domenicociriello2000@gmail.com", "test", first_name="Domenico", last_name="Ciriello")
        other = User.objects.create_user("other@example.com", first_name="Sam", last_name="Hill")
        for organiser in (other, owner):
            with self.subTest(organiser=organiser):
                self.client.force_login(organiser)
                mail.outbox.clear()
                response = self.client.post(reverse("propose", args=["other"]), {
                    "title": "Dinner", "location": "Home", "duration_hours": 2,
                    "start": (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"),
                    "visibility": "public",
                })
                self.assertEqual(response.status_code, 302)
                self.assertCountEqual([m.to for m in mail.outbox],
                                      [[address] for address in {owner.email, organiser.email}])
                for message in mail.outbox:
                    name = "Domenico" if message.to == [owner.email] else "Sam"
                    self.assertTrue(message.body.startswith(f"Hi {name},"))
                    self.assertNotIn(organiser.last_name, message.body)
        event = Event.objects.get(author=owner)
        self.client.post(reverse("moderate"), {"action": "approve", "event": event.pk})
        self.assertEqual(mail.outbox[-1].to, [owner.email])
        self.assertIn("Approved", mail.outbox[-1].subject)
        self.assertTrue(mail.outbox[-1].body.startswith("Hi Domenico,"))
        event.refresh_from_db()
        request = RequestFactory().post("/")
        request.user = owner
        model_admin = admin.site._registry[Event]
        for status in (Event.Status.REJECTED, Event.Status.PENDING, Event.Status.PENDING):
            changed = event.status != status
            event.status = status
            mail.outbox.clear()
            with self.captureOnCommitCallbacks(execute=True):
                model_admin.save_model(request, event, None, change=True)
            self.assertEqual(len(mail.outbox), int(changed))
            if changed:
                self.assertEqual(mail.outbox[0].to, [owner.email])
                self.assertIn(status.label, mail.outbox[0].subject)


class CashGameTests(TestCase):
    def test_invitation_and_balanced_settlement_after_start(self):
        host = User.objects.create_user("host@example.com")
        guest = User.objects.create_user("guest@example.com")
        self.client.force_login(host)
        url = reverse("propose", args=["games-room"])
        self.client.post(url, {"title": "Friday poker", "location": "Home",
            "start": (timezone.localtime() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
            "visibility": "public", "duration_hours": 4, "buy_in": 1000, "euros": "10", "variant": "texan", "cashout": "cash",
            "invite_first": "Sam", "invite_last": "Guest"})
        event = Event.objects.get(author=host)
        self.assertFalse(event.players.filter(pk=guest.pk).exists())
        self.client.force_login(guest)
        url = reverse("detail", args=[event.pk])
        self.client.post(reverse("confirm_invitation", args=[event.named_invitations.get().token]), {"action": "accept", "email": guest.email})
        self.assertTrue(event.players.filter(pk=guest.pk).exists())
        event.status = "approved"
        event.start = timezone.now() - timedelta(hours=4)
        event.save()
        data = {"action": "settle", f"buyins_{host.pk}": 2, f"buyins_{guest.pk}": 1,
            f"chips_{host.pk}": 3000, f"chips_{guest.pk}": 1000}
        self.assertEqual(self.client.post(url, data).status_code, 404)
        self.client.force_login(host)
        self.assertEqual(self.client.post(url, data).status_code, 404)
        self.client.force_login(User.objects.create_superuser("admin@example.com", "test"))
        self.assertContains(self.client.post(url, data), "3,000 chips issued, 4,000 chips counted")
        event.refresh_from_db()
        self.assertFalse(event.settled)
        data[f"chips_{guest.pk}"] = 0
        self.client.post(url, data)
        self.assertContains(self.client.get(url), "€10.00")
        event.refresh_from_db()
        self.assertTrue(event.settled)
        data[f"chips_{host.pk}"] = 2000
        data[f"chips_{guest.pk}"] = 1000
        self.client.post(url, data)
        self.assertContains(self.client.get(url), "Everyone is even.")


    def test_cash_settlement_includes_named_guests_before_confirmation(self):
        host = User.objects.create_user("host@example.com")
        guest = User.objects.create_user("guest@example.com")
        event = Event.objects.create(title="Cash night", category=Event.Category.GAMES,
            start=timezone.now(), status="approved", author=host, buy_in=1000, euros=10, cashout="cash")
        event.players.add(host)
        sam = event.named_invitations.create(first="Sam", last="Hill")
        lee = event.named_invitations.create(first="Lee", last="Green")
        url = reverse("detail", args=[event.pk])
        admin = User.objects.create_superuser("admin@example.com", "test")
        self.client.force_login(admin)
        values = {"action": "save", f"buyins_{host.pk}": 1, f"chips_{host.pk}": 500,
            f"buyins_invite_{sam.pk}": 2, f"chips_invite_{sam.pk}": 2000,
            f"buyins_invite_{lee.pk}": 1, f"chips_invite_{lee.pk}": 1500}
        self.client.post(url, values)
        self.client.force_login(guest)
        self.client.post(reverse("confirm_invitation", args=[sam.token]), {"action": "accept", "email": guest.email})
        event.refresh_from_db()
        self.assertEqual(event.ledger[str(guest.pk)]["buyins"], 2)
        self.assertNotIn(f"invite_{sam.pk}", event.ledger)
        self.client.force_login(admin)
        values[f"buyins_{guest.pk}"] = values.pop(f"buyins_invite_{sam.pk}")
        values[f"chips_{guest.pk}"] = values.pop(f"chips_invite_{sam.pk}")
        values["action"] = "settle"
        self.client.post(url, values)
        self.assertContains(self.client.get(url), "€5.00</strong> to Lee Green")
        self.assertFalse(event.players.filter(first_name="Lee").exists())


class VisibilityTests(TestCase):
    def test_private_event_excluded_and_public_registration_open(self):
        owner = User.objects.create_user("organiser@example.com")
        visitor = User.objects.create_user("visitor@example.com")
        event = Event.objects.create(title="Private dinner", category="food-outings", author=owner,
            start=timezone.now() + timedelta(days=2), visibility="private", status="approved")
        detail = reverse("detail", args=[event.pk])
        join = reverse("reserve", args=[event.pk])
        self.client.force_login(visitor)
        self.assertNotContains(self.client.get("/"), event.title)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.post(join).status_code, 404)
        invitation = event.named_invitations.create(first="Jane", last="Doe")
        verify = reverse("confirm_invitation", args=[invitation.token])
        self.client.post(verify, {"action": "accept", "email": owner.email})
        self.assertFalse(event.players.exists())
        event.visibility = "public"
        event.save()
        self.assertRedirects(self.client.post(join), detail)
        self.assertTrue(event.players.filter(pk=visitor.pk).exists())


class DeleteUserTests(TestCase):
    def test_confirmed_admin_deletion_preserves_events(self):
        admin = User.objects.create_superuser("admin@example.com", "test")
        user = User.objects.create_user("player@example.com")
        event = Event.objects.create(author=user, proposer_name="Alex Hill", start=timezone.now(), title="Game")
        event.players.add(user)
        delete = reverse("admin:eventi_user_delete", args=[user.pk])
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse("admin:eventi_user_change", args=[user.pk])), delete)
        self.assertEqual(self.client.get(delete).status_code, 200)
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertEqual(self.client.post(reverse("admin:eventi_user_delete", args=[admin.pk]), {"post":"yes"}).status_code, 403)
        self.assertEqual(self.client.post(delete, {"post":"yes"}).status_code, 302)
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        event.refresh_from_db()
        self.assertIsNone(event.author_id)
        self.assertEqual(event.organiser_name, "Alex Hill")


class DeleteEventTests(TestCase):
    def test_only_superuser_can_confirm_deletion(self):
        proposer = User.objects.create_user("host@example.com", is_staff=True)
        admin = User.objects.create_superuser("admin@example.com", "test")
        event = Event.objects.create(author=proposer, category=Event.Category.GAMES, title="Poker night", start=timezone.now())
        delete_url = reverse("admin:eventi_event_delete", args=[event.pk])
        detail_url = reverse("detail", args=[event.pk])
        self.client.force_login(proposer)
        self.assertNotContains(self.client.get(detail_url), delete_url)
        self.assertEqual(self.client.post(delete_url, {"post": "yes"}).status_code, 403)
        self.client.force_login(admin)
        self.assertContains(self.client.get(detail_url), delete_url)
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())
        self.assertEqual(self.client.post(delete_url, {"post": "yes"}).status_code, 302)
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())
