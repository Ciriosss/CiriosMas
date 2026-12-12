from django.db import migrations


def convert(apps, schema_editor):
    Event = apps.get_model("eventi", "Event")
    for event in Event.objects.exclude(ledger={}).iterator():
        for row in event.ledger.values():
            row["buyins"] = row.pop("rebuy") + 1
        event.save(update_fields=["ledger"])


def reverse(apps, schema_editor):
    Event = apps.get_model("eventi", "Event")
    for event in Event.objects.exclude(ledger={}).iterator():
        for row in event.ledger.values():
            row["rebuy"] = row.pop("buyins") - 1
        event.save(update_fields=["ledger"])


class Migration(migrations.Migration):
    dependencies = [("eventi", "0005_visibility_and_named_invitations")]
    operations = [migrations.RunPython(convert, reverse)]
