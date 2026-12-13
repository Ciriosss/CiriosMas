from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("eventi", "0009_bestia_bet")]

    operations = [
        migrations.AlterField(
            model_name="event",
            name="food",
            field=models.CharField(
                blank=True,
                choices=[
                    ("Tea and sweets", "Tea and sweets"),
                    ("General lunch", "General lunch"),
                    ("General dinner", "General dinner"),
                    ("Sushi", "Sushi"),
                    ("Hamburger", "Hamburger"),
                    ("Pasta", "Pasta"),
                    ("Drinks only", "Drinks only"),
                ],
                max_length=20,
                verbose_name="Food or drink",
            ),
        ),
    ]
