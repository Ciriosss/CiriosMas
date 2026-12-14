from calendar import Calendar, monthrange
from collections import defaultdict
from datetime import date
from django.core.exceptions import PermissionDenied
from django.utils.crypto import salted_hmac
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from django.db import transaction
from django.db.models import Q
from .forms import LoginForm, InviteForm, BestiaForm, PokerForm, FoodForm, ProposalForm, RegistrationForm
from .models import Event, EventEdit, NamedInvitation
from .forms import event_edit_form


class AccountLoginView(LoginView):
    template_name = "login.html"
    authentication_form = LoginForm


def visible_events(user=None):
    events = Event.objects.filter(status=Event.Status.APPROVED)
    if user is not None and user.is_superuser:
        return events
    visible = Q(visibility="public")
    if user is not None and user.is_authenticated:
        visible |= Q(author=user) | Q(invited=user) | Q(players=user)
    return events.filter(visible).distinct()


def upcoming(user=None):
    return visible_events(user).filter(start__gte=timezone.now()).prefetch_related("players")


def category_name(slug):
    try:
        return Event.Category(slug).label
    except ValueError:
        raise Http404


def moderate(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    if request.method == "POST":
        states = {"approve": Event.Status.APPROVED, "reject": Event.Status.REJECTED}
        state = states.get(request.POST.get("action"))
        if state is None:
            raise Http404
        if "edit" in request.POST:
            messages.info(request, review_edit(request.POST["edit"], state))
            return redirect("moderate")
        changed = Event.objects.filter(pk=request.POST.get("event"), status=Event.Status.PENDING).update(status=state)
        messages.info(request, f"Proposal {state}." if changed else "This proposal has already been reviewed.")
        return redirect("moderate")
    proposals = Event.objects.filter(status=Event.Status.PENDING).select_related("author")
    edits = list(EventEdit.objects.filter(status=Event.Status.PENDING)
                 .select_related("event", "proposed_by").order_by("submitted_at", "pk"))
    for edit in edits:
        edit.rows, edit.conflict = edit_comparison(edit, edit.event)
    return render(request, "moderate.html", {"proposals": proposals, "edits": edits})


def edit_comparison(edit, event):
    editable = event_edit_form(event).fields
    conflict = event.status != Event.Status.APPROVED
    rows = []
    for name, change in edit.changes.items():
        field = Event._meta.get_field(name)
        current = getattr(event, name)
        proposed = field.to_python(change["after"])
        if current != field.to_python(change["before"]) or name not in editable:
            conflict = True
        if name == "start":
            current = timezone.localtime(current).strftime("%d %b %Y, %H:%M %Z")
            proposed = timezone.localtime(proposed).strftime("%d %b %Y, %H:%M %Z")
        choices = dict(field.flatchoices)
        rows.append((field.verbose_name, choices.get(current, current), choices.get(proposed, proposed)))
    return rows, conflict


@transaction.atomic
def review_edit(pk, state):
    edit = get_object_or_404(EventEdit.objects.select_for_update(), pk=pk)
    if edit.status != Event.Status.PENDING:
        return "This change has already been reviewed."
    if state == Event.Status.APPROVED:
        event = Event.objects.select_for_update().get(pk=edit.event_id)
        _, conflict = edit_comparison(edit, event)
        if conflict:
            return "The event has changed. Review the current values before continuing."
        for name, change in edit.changes.items():
            setattr(event, name, Event._meta.get_field(name).to_python(change["after"]))
        event.save(update_fields=list(edit.changes))
    edit.status = state
    edit.save(update_fields=["status"])
    return f"Event change {state}."


@login_required
def propose_edit(request, pk):
    event = get_object_or_404(visible_events(request.user), pk=pk)
    form = event_edit_form(event, request.POST if request.method == "POST" else None)
    before = {name: getattr(event, name) for name in form.fields}
    version = salted_hmac("event-edit", repr((event.pk, before))).hexdigest()
    if request.method == "POST" and form.is_valid():
        if request.POST.get("version") != version:
            messages.info(request, "The event changed while you were editing. Please review its latest details.")
            return redirect("propose_edit", pk=pk)
        changes = {}
        for name, old in before.items():
            new = getattr(form.instance, name)
            if old != new:
                changes[name] = {"before": str(old) if old is not None else None,
                                 "after": str(new) if new is not None else None}
        if changes:
            EventEdit.objects.create(event_id=pk, proposed_by=request.user, changes=changes)
            messages.success(request, "Your changes are awaiting approval.")
            return redirect("detail", pk=pk)
        form.add_error(None, "Change at least one event detail before submitting.")
    return render(request, "form.html", {"form": form, "version": version,
        "title": "Propose changes", "subtitle": before["title"], "button": "Submit for approval",
        "instructions": "The published event will update only if your changes are approved."})


def home(request):
    january = request.GET.get("month") == "2027-01"
    year, month = (2027, 1) if january else (2026, 12)
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])
    by_day = defaultdict(list)
    calendar_events = visible_events(request.user).filter(start__date__range=(start, end))
    for event in calendar_events:
        by_day[timezone.localdate(event.start)].append(event)
    days = [(day, by_day[day]) for day in Calendar().itermonthdates(year, month)]
    return render(request, "home.html", {"month_start": start, "january": january, "days": days, "weekdays": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"], "events": upcoming(request.user), "categories": Event.Category.choices})


def category(request, slug):
    return render(request, "category.html", {"name": category_name(slug), "slug": slug, "events": upcoming(request.user).filter(category=slug)})


def choose_category(request):
    return render(request, "choose.html", {"categories": Event.Category.choices})


@transaction.atomic
def detail(request, pk):
    event = get_object_or_404(Event, pk=pk)
    uid = request.user.pk
    owner = uid == event.author_id and uid is not None
    booked = uid and event.players.filter(pk=uid).exists()
    invited = uid and event.invited.filter(pk=uid).exists()
    if not (owner or invited or booked or request.user.is_superuser or (event.status == "approved" and event.visibility == "public")):
        raise Http404
    invite_form = InviteForm()
    action = request.POST.get("action")
    error = ""
    if request.method == "POST":
        if action in ("accept", "decline") and invited and not event.settled:
            if action == "accept":
                event.players.add(request.user)
            event.invited.remove(request.user)
        elif action == "invite" and owner and not event.settled:
            invite_form = InviteForm(request.POST)
            if invite_form.is_valid():
                add_invitations(event, invite_form.cleaned_data["invitees"])
        elif action in ("save", "settle") and request.user.is_superuser and event.cashout == "cash" and (action == "settle" or not event.settled) and event.status == "approved":
            try:
                record_round(event, request.POST, action == "settle")
            except ValueError as exc:
                error = str(exc)
        else:
            raise Http404
        if not error and not invite_form.errors:
            return redirect("detail", pk=pk)
    players = list(event.players.order_by("pk"))
    roster = cash_roster(event) if event.cashout == "cash" and (request.user.is_superuser or owner or booked) else {}
    rows = []
    for key, (name, status) in roster.items():
        row = event.ledger.get(key, {})
        if error:
            row = {"buyins": request.POST.get("buyins_" + key, ""), "chips": request.POST.get("chips_" + key, "")}
        rows.append((key, name, status, row))
    return render(request, "detail.html", {"event": event, "share_url": request.build_absolute_uri(reverse("detail", args=[event.pk])), "owner": owner, "invited": invited, "booked": booked,
        "now": timezone.now(), "players": players, "rows": rows, "invite_form": invite_form, "error": error, "transfers": transfers(event, roster) if event.settled else []})


def cash_roster(event):
    roster = {}
    for users, status in [(event.invited, "Awaiting confirmation"), (event.players, "Confirmed")]:
        for user in users.order_by("pk"):
            roster[str(user.pk)] = (user.get_full_name() or user.email, status)
    for invite in event.named_invitations.order_by("pk"):
        roster[f"invite_{invite.pk}"] = (f"{invite.first} {invite.last}", "Awaiting confirmation")
    for key, row in event.ledger.items():
        roster.setdefault(key, (row.get("name", key), "Recorded player"))
    if event.settled:
        return {key: roster[key] for key in event.ledger}
    return roster


def record_round(event, data, final):
    ledger = {}
    issued = counted = 0
    for key, (name, _) in cash_roster(event).items():
        buyins = data.get("buyins_" + key, "")
        chips = data.get("chips_" + key, "")
        if not buyins.isascii() or not buyins.isdigit() or len(buyins) > 9 or int(buyins) < 1:
            raise ValueError("Enter a positive whole number of total buy-ins for every participant.")
        if (chips or final) and (not chips.isascii() or not chips.isdigit() or len(chips) > 15):
            raise ValueError("Enter a non-negative final chip count for every participant.")
        ledger[key] = {"name": name, "buyins": int(buyins), "chips": int(chips) if chips else None}
        issued += int(buyins) * event.buy_in
        counted += int(chips or 0)
    if final and (not ledger or issued != counted):
        raise ValueError(f"Cannot settle: {issued:,} chips issued, {counted:,} chips counted.")
    event.ledger = ledger
    event.settled = final
    event.save(update_fields=["ledger", "settled"])


def transfers(event, roster):
    # Allocate fractional cents by largest remainder so returns exactly match the pot.
    cents = int(event.euros * 100)
    balances = []
    for key, (name, _) in roster.items():
        row = event.ledger[key]
        value, remainder = divmod(row["chips"] * cents, event.buy_in)
        balances.append([value - row["buyins"] * cents, remainder, name])
    balances.sort(key=lambda item: -item[1])
    leftover_cents = -sum(item[0] for item in balances)
    for item in balances[:leftover_cents]:
        item[0] += 1
    debt = sorted(([ -n, email] for n, _, email in balances if n < 0), reverse=True)
    credit = sorted(([n, email] for n, _, email in balances if n > 0), reverse=True)
    payments = []
    while debt and credit:
        payer, receiver = debt[0], credit[0]
        amount = min(payer[0], receiver[0])
        payments.append((payer[1], receiver[1], f"{amount // 100}.{amount % 100:02d}"))
        payer[0] -= amount
        receiver[0] -= amount
        if not payer[0]:
            debt.pop(0)
        if not receiver[0]:
            credit.pop(0)
    return payments


@login_required
def propose(request, slug, bestia=False):
    name = category_name(slug)
    form_type = {"games-room": PokerForm, "food-outings": FoodForm}.get(slug, ProposalForm)
    if bestia:
        form_type = BestiaForm
    form = form_type(request.POST if request.method == "POST" else None,
        initial={"start": timezone.localtime().replace(hour=21, minute=0, second=0, microsecond=0)})
    form.fields["invitees"].widget.attrs["organiser"] = request.user.get_full_name() or request.user.email
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.proposer_name = request.user.get_full_name()
        event.author = request.user
        event.category = slug
        with transaction.atomic():
            event.save()
            event.players.add(request.user)
            add_invitations(event, form.cleaned_data["invitees"])
        messages.success(request, "Your proposal has been submitted and is pending approval. It is not confirmed yet.")
        return redirect("detail", pk=event.pk)
    return render(request, "form.html", {"title": "Schedule a Bestia game" if bestia else "Schedule a poker night" if slug == "games-room" else "Propose an event", "subtitle": name, "form": form, "button": "Submit proposal"})


def register(request):
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        target = request.GET.get("next", "")
        return redirect(target if url_has_allowed_host_and_scheme(target, {request.get_host()}) else "home")
    return render(request, "form.html", {"title": "Create an account", "form": form, "button": "Sign up"})

@login_required
@transaction.atomic
def reserve(request, pk):
    event = get_object_or_404(upcoming(), pk=pk, settled=False)
    if request.method == "POST":
        if request.POST.get("cancel"):
            if not event.ledger and request.user.pk != event.author_id:
                event.players.remove(request.user)
        else:
            event.players.add(request.user)
            event.invited.remove(request.user)
    return redirect("detail", pk=pk)


def game(request, game):
    if game == "poker":
        return redirect("propose", slug=Event.Category.GAMES)
    names = {"poker": "Poker", "roulette": "Roulette", "slots": "Slots", "horses": "Horse racing"}
    if game not in names:
        raise Http404
    return render(request, "game.html", {"game": game, "name": names[game], "events": upcoming(request.user).filter(category=Event.Category.GAMES, buy_in__isnull=False)})


def add_invitations(event, names):
    NamedInvitation.objects.bulk_create([NamedInvitation(event=event, first=first, last=last) for first, last in names])


@login_required
@transaction.atomic
def confirm_invitation(request, token):
    invitation = get_object_or_404(NamedInvitation, token=token, event__settled=False)
    event = invitation.event
    error = ""
    if request.method == "POST":
        if request.POST.get("email", "").strip().lower() != request.user.email.lower():
            error = "Enter the email address of your signed-in account."
        else:
            if request.POST.get("action") == "accept":
                event.players.add(request.user)
                if not request.user.get_full_name():
                    request.user.first_name, request.user.last_name = invitation.first, invitation.last
                    request.user.save(update_fields=["first_name", "last_name"])
                saved = event.ledger.pop(f"invite_{invitation.pk}", None)
                if saved is not None:
                    key = str(request.user.pk)
                    existing = event.ledger.get(key)
                    if existing:
                        # Both recorded seats contributed an initial buy-in.
                        saved["buyins"] += existing["buyins"]
                        stacks = [existing["chips"], saved["chips"]]
                        saved["chips"] = sum(stacks) if None not in stacks else None
                    event.ledger[key] = saved
                    event.save(update_fields=["ledger"])
                event.invited.remove(request.user)
                invitation.delete()
                return redirect("detail", pk=event.pk)
            if request.POST.get("action") == "decline":
                invitation.delete()
                return redirect("home")
    return render(request, "confirm_invitation.html", {"invitation": invitation, "error": error})
