"""Create clearly-fictional demo data so reviewers can explore the app.

Students in pesantren usually memorize Juz 30 backwards, from An-Nas (114)
toward An-Naba' (78), so the generator follows that order.
"""

import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from tracker.models import Halaqah, Session, Student, Surah

NAMES = [
    "Aisyah", "Khadijah", "Maryam", "Zainab", "Hafsah", "Ruqayyah",
    "Salma", "Nabila", "Azzahra", "Kayla", "Naura", "Syifa",
]


class Command(BaseCommand):
    help = "Seed fictional demo data (users: mentor1/mentor2/admin, password: demo12345)."

    @transaction.atomic
    def handle(self, *args, **opts):
        rng = random.Random(42)
        User = get_user_model()
        Session.objects.all().delete()
        Student.objects.all().delete()
        Halaqah.objects.all().delete()

        admin, _ = User.objects.get_or_create(username="admin", defaults={"is_staff": True, "is_superuser": True})
        admin.set_password("demo12345"); admin.save()
        mentors = []
        for i, full in enumerate(["Ustadzah Hana", "Ustadzah Laila"], start=1):
            u, _ = User.objects.get_or_create(username=f"mentor{i}")
            u.first_name = full; u.set_password("demo12345"); u.save()
            mentors.append(u)

        surahs = list(Surah.objects.order_by("-number"))  # 114 -> 78
        today = timezone.localdate()
        for h_idx, mentor in enumerate(mentors):
            halaqah = Halaqah.objects.create(name=f"Halaqah {'AB'[h_idx]}", mentor=mentor)
            for s_idx in range(6):
                name = NAMES[h_idx * 6 + s_idx]
                student = Student.objects.create(
                    student_id=f"26{h_idx}{s_idx:02d}", name=name, halaqah=halaqah
                )
                pace = rng.choice([3, 4, 5, 6, 8])  # ayahs per session
                stopped_days_ago = rng.choice([0, 0, 0, 1, 2, 10])  # some students go quiet
                surah_i, ayah = 0, 1
                day = today - timedelta(days=56)
                while day <= today - timedelta(days=stopped_days_ago) and surah_i < len(surahs):
                    if day.weekday() != 4:  # no halaqah on Friday
                        surah = surahs[surah_i]
                        end = min(ayah + pace - 1, surah.ayah_count)
                        grade = rng.choices("ABCD", weights=[3, 4, 2, 1])[0]
                        Session.objects.create(
                            student=student, date=day, kind=Session.Kind.ZIYADAH, surah=surah,
                            ayah_start=ayah, ayah_end=end, grade=grade, recorded_by=mentor,
                            notes="Repeat next session" if grade == "D" else "",
                        )
                        if grade != "D":
                            if end == surah.ayah_count:
                                surah_i, ayah = surah_i + 1, 1
                            else:
                                ayah = end + 1
                    day += timedelta(days=1)
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Student.objects.count()} students, {Session.objects.count()} sessions."
        ))
