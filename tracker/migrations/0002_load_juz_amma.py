"""Load the surahs of Juz 30 (Juz Amma), the usual starting juz in pesantren.

Kept as a data migration so every environment (dev, test, production)
has identical reference data. Extend this list to cover more juz later.
"""

from django.db import migrations

JUZ_AMMA = [
    (78, "An-Naba'", 40), (79, "An-Nazi'at", 46), (80, "'Abasa", 42),
    (81, "At-Takwir", 29), (82, "Al-Infitar", 19), (83, "Al-Mutaffifin", 36),
    (84, "Al-Insyiqaq", 25), (85, "Al-Buruj", 22), (86, "At-Tariq", 17),
    (87, "Al-A'la", 19), (88, "Al-Ghasyiyah", 26), (89, "Al-Fajr", 30),
    (90, "Al-Balad", 20), (91, "Asy-Syams", 15), (92, "Al-Lail", 21),
    (93, "Ad-Duha", 11), (94, "Asy-Syarh", 8), (95, "At-Tin", 8),
    (96, "Al-'Alaq", 19), (97, "Al-Qadr", 5), (98, "Al-Bayyinah", 8),
    (99, "Az-Zalzalah", 8), (100, "Al-'Adiyat", 11), (101, "Al-Qari'ah", 11),
    (102, "At-Takasur", 8), (103, "Al-'Asr", 3), (104, "Al-Humazah", 9),
    (105, "Al-Fil", 5), (106, "Quraisy", 4), (107, "Al-Ma'un", 7),
    (108, "Al-Kausar", 3), (109, "Al-Kafirun", 6), (110, "An-Nasr", 3),
    (111, "Al-Lahab", 5), (112, "Al-Ikhlas", 4), (113, "Al-Falaq", 5),
    (114, "An-Nas", 6),
]


def load(apps, schema_editor):
    Surah = apps.get_model("tracker", "Surah")
    Surah.objects.bulk_create(
        [Surah(number=n, name=name, ayah_count=c) for n, name, c in JUZ_AMMA]
    )


def unload(apps, schema_editor):
    apps.get_model("tracker", "Surah").objects.filter(number__gte=78).delete()


class Migration(migrations.Migration):
    dependencies = [("tracker", "0001_initial")]
    operations = [migrations.RunPython(load, unload)]
