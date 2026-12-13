# CiriosMas

Local Christmas event calendar with Django and SQLite. Event times use Europe/Rome.

## Quick start

Run these commands in PowerShell from the project directory.

```powershell
python -c "from pathlib import Path; import secrets; p = Path('.django-secret'); p.exists() or p.write_text(secrets.token_urlsafe(64), encoding='utf-8')"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/. In the prepared workspace the environment and database already exist. To load sample events into a new database, run `.\.venv\Scripts\python.exe manage.py demo_natale`.

## Proposals and bookings

Under Propose event on the home page, choose a category and open its proposal form. Poker proposals include the date, time, venue, chips and euros per buy-in, poker variant and cash-out method. Choose Public or Private. Proposals use the name on your account. Add invitees by name, then share their individual invitation links from the event page. Each guest signs in and enters their account email to accept or decline. Approved public events accept registrations from any signed-in user before the start time. Private events are accessible to the proposer, participants, invited guests and superusers. Superusers can select Edit event on the detail page. The proposer is included as a confirmed participant. Food event options include Tea and sweets, General lunch, General dinner, Sushi, Hamburger, Pasta and Drinks only.

Sign in as the superuser at /admin/, select the proposal under Events and apply **Approve selected proposals** or **Reject selected proposals**. Approved upcoming events appear on the home and category pages. Signed-in players can reserve or cancel a seat from a poker event’s detail page.

CiriosMas emails `domenicociriello2000@gmail.com` and the organiser when someone creates an event. If both addresses match, it sends one message. Subsequent status changes are emailed to the organiser. Local development uses SMTP when `EMAIL_HOST` is set and prints messages to the console otherwise.

### Production email on Render

On a host that permits outbound SMTP, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` in the service environment. Use the same Gmail SMTP settings as local development: `EMAIL_HOST=smtp.gmail.com`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=true`, `EMAIL_USE_SSL=false`, your Gmail address in `EMAIL_HOST_USER`, and its app password in `EMAIL_HOST_PASSWORD`. Render Free web services block this port.

The default production backend sends through the Gmail API over HTTPS. To authorise the sender once:

1. Enable the Gmail API in your Google Cloud project and configure the OAuth consent screen. For long-lived access with a personal Gmail account, set the external app's publishing status to **In production** before issuing the token. Gmail refresh tokens issued in **Testing** normally expire after seven days.
2. Create an OAuth client of type **Web application** and add `https://developers.google.com/oauthplayground` as an authorised redirect URI.
3. In the [Google OAuth Playground](https://developers.google.com/oauthplayground/), open settings, select **Use your own OAuth credentials**, enter that client ID and secret, and select **Offline** access. Authorise the scope `https://www.googleapis.com/auth/gmail.send` while signed in as `domenicociriello2000@gmail.com`. Exchange the authorisation code for tokens.
4. In the Render service's **Environment** tab, set `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, and `GMAIL_REFRESH_TOKEN` from the preceding steps. Save and deploy the version containing the Gmail backend. The default sender is `CiriosMas <domenicociriello2000@gmail.com>`.
5. Create an event with your own account on the deployed site. Check the sender account’s Sent folder for the creation email and the recipient’s inbox for delivery.

## Arcade

Roulette, slots and horse racing share 1,000 starting play chips stored in the browser for the local site address. Each game shows its payout rules. At zero balance you can start again.

## Cash settlement

Superusers enter total buy-ins (one by default) and final chip stacks for all players. The total must equal the chips issued. After settlement a superuser can correct the counts and recalculate the suggested euro transfers.
