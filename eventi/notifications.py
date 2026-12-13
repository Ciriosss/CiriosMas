"""Email notifications for important CiriosMas activity."""

import logging

from django.conf import settings
from django.core.mail import send_mail


NOTIFICATION_ADDRESS = "domenicociriello2000@gmail.com"
logger = logging.getLogger(__name__)


def _send(subject, body):
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[NOTIFICATION_ADDRESS],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Could not send CiriosMas notification: %s", subject)


def notify_registration(user):
    name = user.get_full_name() or "Not provided"
    _send(
        "CiriosMas | New account registered",
        "A new account has been created on CiriosMas.\n\n"
        f"Name: {name}\nEmail: {user.email}\n\n"
        "You are receiving this notification because you administer CiriosMas.",
    )


def notify_proposal(event):
    _send(
        "CiriosMas | Event proposal awaiting review",
        "A new event proposal has been submitted and is awaiting approval.\n\n"
        f"Event: {event.title}\nCategory: {event.get_category_display()}\n"
        f"Proposed by: {event.organiser_name}\nWhen: {event.start:%A, %d %B %Y at %H:%M}\n"
        f"Location: {event.location}\nVisibility: {event.get_visibility_display()}\n\n"
        "Please review the proposal in the CiriosMas administration area.",
    )


def notify_proposal_decision(event, status):
    decision = "approved" if status == "approved" else "rejected"
    _send(
        f"CiriosMas | Event proposal {decision}",
        f"An event proposal has been {decision}.\n\n"
        f"Event: {event.title}\nCategory: {event.get_category_display()}\n"
        f"Proposed by: {event.organiser_name}\nWhen: {event.start:%A, %d %B %Y at %H:%M}\n"
        f"Location: {event.location}\n\n"
        "This is an automated CiriosMas administration notification.",
    )
