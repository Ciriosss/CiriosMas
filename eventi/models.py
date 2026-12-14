import uuid
from datetime import timedelta
from django.core.validators import MinValueValidator
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra):
        for flag in ("is_staff", "is_superuser"):
            if not extra.setdefault(flag, True):
                raise ValueError(f"{flag} must be True.")
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="unique_email_ci")]


class Event(models.Model):
    class Category(models.TextChoices):
        GAMES = "games-room", "Games room"
        FOOD = "food-outings", "Food & beverage"
        CINEMA = "sofa-cinema", "Sofa cinema"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    FOOD_CHOICES = [(name, name) for name in ("Tea and sweets", "General lunch", "General dinner", "Sushi", "Hamburger", "Pasta", "Drinks only")]
    bestia_bet = models.DecimalField('Bet (€)', max_digits=9, decimal_places=2, null=True, blank=True)
    buy_in = models.PositiveIntegerField("Buy-in (chips)", null=True, blank=True)
    rebuy = models.TextField(blank=True, editable=False)
    euros = models.DecimalField("Buy-in (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    variant = models.CharField(max_length=12, choices=[("italian", "Italian poker"), ("texan", "Texas hold’em")], blank=True)
    cashout = models.CharField(max_length=12, choices=[("cash", "Cash"), ("tournament", "Tournament")], blank=True)
    invited = models.ManyToManyField(User, blank=True, related_name="event_invitations")
    ledger = models.JSONField(default=dict, editable=False)
    settled = models.BooleanField(default=False, editable=False)
    food = models.CharField("Food or drink", max_length=20, choices=FOOD_CHOICES, blank=True)
    players = models.ManyToManyField(User, blank=True, related_name="poker_bookings")
    visibility = models.CharField(max_length=7, choices=[("public", "Public"), ("private", "Private")], default="public")
    proposer_name = models.CharField(max_length=301, blank=True)
    title = models.CharField("Title", max_length=100)
    category = models.CharField("Category", choices=Category, max_length=20)
    start = models.DateTimeField("Date and time")
    duration_hours = models.PositiveSmallIntegerField("Duration (hours)", default=4, validators=[MinValueValidator(1)])
    location = models.CharField("Location", max_length=120, default="Cirios house")
    description = models.TextField("Description", blank=True)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, editable=False)
    status = models.CharField("Status", choices=Status, max_length=10, default=Status.PENDING)

    class Meta:
        ordering = ["start", "pk"]
        verbose_name = "event"
        verbose_name_plural = "events"

    @property
    def end(self):
        return self.start + timedelta(hours=self.duration_hours)

    @property
    def organiser_name(self):
        if self.proposer_name:
            return self.proposer_name
        if self.author_id:
            return self.author.get_full_name() or self.author.email
        return "Former organiser"

    def __str__(self):
        return self.title

class EventEdit(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    proposed_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Event.Status, default=Event.Status.PENDING)
    changes = models.JSONField()


class NamedInvitation(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="named_invitations")
    first = models.CharField(max_length=150)
    last = models.CharField(max_length=150)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
