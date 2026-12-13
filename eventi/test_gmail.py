import base64
import json
from email import policy
from email.parser import BytesParser
from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import parse_qs
from unittest.mock import patch

from django.core.mail import send_mail
from django.test import SimpleTestCase, override_settings


@override_settings(EMAIL_BACKEND="eventi.gmail.GmailBackend", GMAIL_CLIENT_ID="client",
                   GMAIL_CLIENT_SECRET="secret", GMAIL_REFRESH_TOKEN="refresh")
class GmailDeliveryTests(SimpleTestCase):
    @patch("eventi.gmail.urlopen")
    def test_sends_notification_over_https(self, open_url):
        open_url.side_effect = [BytesIO(b'{"access_token":"access"}'), BytesIO(b'{"id":"sent"}')]
        sender = "CiriosMas <domenicociriello2000@gmail.com>"
        self.assertEqual(send_mail("🎄 Dinner", "Hi Sam,\nHappy holidays!", sender, ["sam@example.com"]), 1)
        token_request, send_request = [call.args[0] for call in open_url.call_args_list]
        self.assertEqual(token_request.full_url, "https://oauth2.googleapis.com/token")
        self.assertEqual(parse_qs(token_request.data.decode())["refresh_token"], ["refresh"])
        self.assertEqual(send_request.full_url, "https://gmail.googleapis.com/gmail/v1/users/me/messages/send")
        self.assertEqual(send_request.get_header("Authorization"), "Bearer access")
        mime = BytesParser(policy=policy.default).parsebytes(
            base64.urlsafe_b64decode(json.loads(send_request.data)["raw"])
        )
        self.assertEqual(mime["Subject"], "🎄 Dinner")
        self.assertEqual(mime["From"], sender)
        self.assertEqual(mime["To"], "sam@example.com")
        self.assertIn("Hi Sam,", mime.get_content())

    @patch("eventi.gmail.urlopen")
    def test_failed_authorization_is_reported_without_sending(self, open_url):
        open_url.side_effect = HTTPError("https://oauth2.googleapis.com/token", 400, "Bad Request", {}, None)
        with self.assertRaises(HTTPError):
            send_mail("Dinner", "Hi Sam", "sender@example.com", ["sam@example.com"])
        self.assertEqual(open_url.call_count, 1)
