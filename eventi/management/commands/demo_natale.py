from datetime import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from eventi.models import Event, User


class Command(BaseCommand):
    help = "Load four sample Christmas events."

    def handle(self, *args, **options):
        now = timezone.localtime()
        year = now.year + (now.month == 12 and now.day >= 18)
        examples = [
            (18, 21, "games-room", "Poker by the Christmas tree", "Marco’s house", "Cards, chips and panettone with friends."),
            (20, 20, "food-outings", "Christmas dinner", "Trattoria del Borgo", "Meet for a festive pasta dinner."),
            (22, 19, "sofa-cinema", "Christmas film marathon", "Giulia’s living room", "Bring a blanket and your favourite Christmas film."),
            (23, 16, "other", "Christmas gift exchange", "Anna’s house", "Spend the afternoon opening presents together."),
        ]
        host, _ = User.objects.get_or_create(email="host@ciriosmas.invalid", defaults={"first_name": "CiriosMas", "last_name": "host", "is_active": False, "password": "!"})
        for day, hour, category, title, location, description in examples:
            start = timezone.make_aware(datetime(year, 12, day, hour))
            Event.objects.get_or_create(title=title, start=start, category=category, author=host, defaults={
                "buy_in": 20 if category == "games-room" else None, "food": "Pasta" if category == "food-outings" else "",
                "location": location, "description": description, "status": Event.Status.APPROVED,
            })
        self.stdout.write(f"Sample events available for December {year}.")