from decimal import Decimal
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone
from .models import Event, User


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email")

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(label="First name", max_length=150)
    last_name = forms.CharField(label="Surname", max_length=150)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def clean_email(self):
        return self.cleaned_data["email"].lower()


class InviteNames(forms.Widget):
    template_name = "invite_rows.html"

    def value_from_datadict(self, data, files, name):
        first = data.getlist("invite_first")
        last = data.getlist("invite_last")
        from itertools import zip_longest
        return list(zip_longest(first, last, fillvalue=""))

    def format_value(self, value):
        return value or [("", "")]


class NameRows(forms.Field):
    widget = InviteNames

    def clean(self, value):
        rows = []
        for first, last in value or []:
            first, last = first.strip(), last.strip()
            if not (first or last):
                continue
            if not first or not last or max(len(first), len(last)) > 150:
                raise forms.ValidationError("Enter both names in each invitation row (up to 150 characters each).")
            rows.append((first, last))
        return rows


class InviteForm(forms.Form):
    invitees = NameRows(label="Invite participants", required=False)


class ProposalForm(InviteForm, forms.ModelForm):

    class Meta:
        model = Event
        fields = ["title", "visibility", "start", "duration_hours", "location", "description"]
        widgets = {"visibility": forms.RadioSelect, "start": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}), "description": forms.Textarea(attrs={"rows": 3})}

    def clean_start(self):
        start = self.cleaned_data["start"]
        if self.instance.pk and start == timezone.localtime(self.instance.start).replace(second=0, microsecond=0):
            return self.instance.start
        if start <= timezone.now():
            raise forms.ValidationError("Choose a future date.")
        return start

class CardGameForm(ProposalForm):
    location = forms.CharField(initial="Cirios house", disabled=True)


class BestiaForm(CardGameForm):
    bestia_bet = forms.DecimalField(label="Bet (€)", max_digits=9, decimal_places=2, min_value=Decimal("0.01"))

    class Meta(CardGameForm.Meta):
        fields = [*CardGameForm.Meta.fields, "bestia_bet"]


class PokerForm(CardGameForm):
    buy_in = forms.IntegerField(label="Buy-in (chips)", min_value=1)

    euros = forms.DecimalField(label="Buy-in (€)", min_value=Decimal("0.01"), max_digits=9, decimal_places=2)
    variant = forms.ChoiceField(label="Poker variant", widget=forms.RadioSelect, choices=Event._meta.get_field("variant").choices)
    cashout = forms.ChoiceField(label="Cash-out method", widget=forms.RadioSelect, choices=Event._meta.get_field("cashout").choices)

    class Meta(ProposalForm.Meta):
        fields = [*ProposalForm.Meta.fields, "buy_in", "euros", "variant", "cashout"]


class FoodForm(ProposalForm):
    food = forms.ChoiceField(label="Food or drink", choices=[("", "Choose an option"), *Event.FOOD_CHOICES])

    class Meta(ProposalForm.Meta):
        fields = [*ProposalForm.Meta.fields, "food"]


def event_edit_form(event, data=None):
    form_type = ProposalForm
    if event.category == Event.Category.FOOD:
        form_type = FoodForm
    elif event.category == Event.Category.GAMES:
        if event.bestia_bet is not None:
            form_type = BestiaForm
        elif event.buy_in is not None:
            form_type = PokerForm
    form = form_type(data, instance=event)
    del form.fields["invitees"]
    if event.ledger or event.settled:
        for field in ("buy_in", "euros", "variant", "cashout", "bestia_bet"):
            form.fields.pop(field, None)
    for name in ("food", "variant", "cashout", "euros"):
        if name in form.fields and not getattr(event, name):
            form.fields[name].required = False
    return form
