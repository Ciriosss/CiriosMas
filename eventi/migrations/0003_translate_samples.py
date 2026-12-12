from django.db import migrations


def translate_samples(apps, schema_editor):
    events = apps.get_model("eventi", "Event").objects
    events.filter(**{'category': 'games-room', 'title': 'Poker sotto l’albero', 'location': 'Casa di Marco', 'description': 'Carte, fiches e panettone per una serata tra amici.', 'author': None}).update(**{'title': 'Poker by the Christmas tree', 'location': 'Marco’s house', 'description': 'Cards, chips and panettone with friends.', 'buy_in': 20})
    events.filter(**{'category': 'food-outings', 'title': 'Cena degli auguri', 'location': 'Trattoria del Borgo', 'description': 'Ci ritroviamo a tavola per scambiarci gli auguri.', 'author': None}).update(**{'title': 'Christmas dinner', 'location': 'Trattoria del Borgo', 'description': 'Meet for a festive pasta dinner.', 'food': 'Pasta'})
    events.filter(**{'category': 'sofa-cinema', 'title': 'Maratona di film di Natale', 'location': 'Salotto di Giulia', 'description': 'Porta una coperta e il tuo film di Natale preferito.', 'author': None}).update(**{'title': 'Christmas film marathon', 'location': 'Giulia’s living room', 'description': 'Bring a blanket and your favourite Christmas film.'})
    events.filter(**{'category': 'other', 'title': 'Scambio dei regali', 'location': 'Casa di Anna', 'description': 'Un pomeriggio insieme per scartare i regali.', 'author': None}).update(**{'title': 'Christmas gift exchange', 'location': 'Anna’s house', 'description': 'Spend the afternoon opening presents together.'})


class Migration(migrations.Migration):
    dependencies = [("eventi", "0002_game_options")]
    operations = [migrations.RunPython(translate_samples, migrations.RunPython.noop)]
