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

CiriosMas emails `domenicociriello2000@gmail.com` and the organiser when someone creates an event. If both addresses match, it sends one message. Subsequent status changes are emailed to the organiser. Configure SMTP in the deployment environment with `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `EMAIL_USE_SSL`. Set `DEFAULT_FROM_EMAIL` to an address authorized by the mail provider. In local development, messages are printed to the console when `EMAIL_HOST` is unset.

## Arcade

Roulette, slots and horse racing share 1,000 starting play chips stored in the browser for the local site address. Each game shows its payout rules. At zero balance you can start again.

## Cash settlement

Superusers enter total buy-ins (one by default) and final chip stacks for all players. The total must equal the chips issued. After settlement a superuser can correct the counts and recalculate the suggested euro transfers.
