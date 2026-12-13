"""Email notifications for important CiriosMas activity."""

import logging
from functools import wraps

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone


logger = logging.getLogger(__name__)


def best_effort_notification(function):
    """Keep every notification failure from interrupting the user action."""
    @wraps(function)
    def wrapped(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except Exception:
            logger.exception("Could not prepare CiriosMas notification")
            return None

    return wrapped


def _send(subject, body, recipient):
    if not recipient:
        return
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Could not send CiriosMas notification: %s", subject)


@best_effort_notification
def notify_registration(user):
    name = user.first_name.strip() or "there"
    _send(
        "Welcome to CiriosMas",
        f"Hi {name},\n\n"
        "Welcome to CiriosMas! Your account is ready. You can now propose events, "
        "join upcoming gatherings and make plans with friends.\n\n"
        "When you submit a proposal, we will email you to confirm receipt and let you "
        "know when it has been approved or rejected.\n\n"
        "We look forward to seeing you soon.\nThe CiriosMas team",
        user.email,
    )


@best_effort_notification
def notify_proposal(event):
    author_name = event.author.first_name.strip() if event.author_id else ""
    body = (
        "It’s lovely to have a reason to get together over the holidays!\n\n"
        f"📅 When: {timezone.localtime(event.start):%d %B %Y at %H:%M}\n"
        f"📍 Where: {event.location}\nStatus: {event.get_status_display()}\n"
        f"Category: {event.get_category_display()}\nVisibility: {event.get_visibility_display()}\n\n"
        "Warm wishes and happy holidays,\nThe CiriosMas team ✨"
    )
    subject = f"🎄 CiriosMas · New event: {event.title}"
    owner_address = "domenicociriello2000@gmail.com"
    if not event.author_id or event.author.email.casefold() != owner_address:
        intro = f"Hi Domenico,\n\n{author_name or 'An organiser'} proposed “{event.title}”. 🎄"
        _send(subject, f"{intro}\n{body}", owner_address)
    if event.author_id:
        intro = f"Hi {author_name or 'there'},\n\nThank you for proposing “{event.title}”! 🎄"
        _send(subject, f"{intro}\n{body}", event.author.email)


@best_effort_notification
def notify_proposal_decision(event, status):
    if event.author_id:
        message = {
            "approved": "It’s confirmed! Thanks for bringing everyone together. See you there! 🎄",
            "pending": "Your event is back under review. We’ll email you when there’s news.",
            "rejected": "We couldn’t approve your proposal this time. Thank you for thinking of the group. "
                        "If you have another idea, we’d love to hear it.",
        }[status]
        _send(
            f"CiriosMas · {event.Status(status).label}: {event.title}",
            f"Hi {event.author.first_name.strip() or 'there'},\n\nHere’s an update on “{event.title}”. "
            f"{message}\n\nWarm wishes and happy holidays,\nThe CiriosMas team ✨",
            event.author.email,
        )
