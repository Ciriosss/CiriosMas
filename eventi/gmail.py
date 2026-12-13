"""Django email backend for hosts that restrict outbound SMTP."""

import base64
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


class GmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        messages = [message for message in email_messages if message.recipients()]
        if not messages:
            return 0
        credentials = {
            "client_id": settings.GMAIL_CLIENT_ID,
            "client_secret": settings.GMAIL_CLIENT_SECRET,
            "refresh_token": settings.GMAIL_REFRESH_TOKEN,
        }
        if not all(credentials.values()):
            raise ImproperlyConfigured(
                "Set GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET and GMAIL_REFRESH_TOKEN "
                "in the Render environment to enable Gmail delivery."
            )
        sent = 0
        try:
            token_request = Request(
                "https://oauth2.googleapis.com/token",
                data=urlencode({**credentials, "grant_type": "refresh_token"}).encode(),
            )
            with urlopen(token_request, timeout=10) as response:
                token = json.load(response)["access_token"]
            for message in messages:
                mime = message.message()
                if message.bcc:
                    mime["Bcc"] = ", ".join(message.bcc)
                raw = base64.urlsafe_b64encode(mime.as_bytes(linesep="\r\n")).decode("ascii")
                request = Request(
                    "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                    data=json.dumps({"raw": raw}).encode(),
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
                with urlopen(request, timeout=10):
                    sent += 1
        except OSError:
            if not self.fail_silently:
                raise
        return sent
