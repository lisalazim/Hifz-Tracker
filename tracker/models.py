"""Data model for tracking Quran memorization (hifz) in a pesantren halaqah.

Domain terms
------------
- Halaqah   : a small study circle led by one mentor (ustadz/ustadzah).
- Setoran   : a recitation session where a student recites to the mentor.
- Ziyadah   : recitation of NEW memorization (adds to progress).
- Murajaah  : review of previously memorized verses (does not add progress).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Surah(models.Model):
    number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=50)
    ayah_count = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"{self.number}. {self.name}"


class Halaqah(models.Model):
    name = models.CharField(max_length=100, unique=True)
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="halaqahs"
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "halaqahs"

    def __str__(self):
        return self.name


class Student(models.Model):
    student_id = models.CharField("NIS", max_length=20, unique=True)
    name = models.CharField(max_length=100)
    halaqah = models.ForeignKey(Halaqah, on_delete=models.PROTECT, related_name="students")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.student_id})"

    # --- progress -------------------------------------------------------
    def memorized_ayahs(self):
        """Return a set of (surah_number, ayah) pairs passed in ziyadah.

        Using a set means overlapping or repeated sessions are never
        double-counted -- a common bug in spreadsheet-based tracking.
        """
        passed = self.sessions.filter(
            kind=Session.Kind.ZIYADAH, grade__in=Session.PASSING_GRADES
        ).select_related("surah")
        memorized = set()
        for s in passed:
            for ayah in range(s.ayah_start, s.ayah_end + 1):
                memorized.add((s.surah.number, ayah))
        return memorized

    def progress_by_surah(self, surahs=None):
        surahs = surahs if surahs is not None else Surah.objects.all()
        memorized = self.memorized_ayahs()
        rows = []
        for surah in surahs:
            done = sum(1 for (n, _) in memorized if n == surah.number)
            rows.append(
                {
                    "surah": surah,
                    "done": done,
                    "percent": round(100 * done / surah.ayah_count) if surah.ayah_count else 0,
                }
            )
        return rows

    def progress_percent(self):
        total = Surah.objects.aggregate(t=models.Sum("ayah_count"))["t"] or 0
        if not total:
            return 0
        return round(100 * len(self.memorized_ayahs()) / total)

    def last_session(self):
        return self.sessions.order_by("-date", "-id").first()


class Session(models.Model):
    class Kind(models.TextChoices):
        ZIYADAH = "ZIY", "Ziyadah (new)"
        MURAJAAH = "MUR", "Murajaah (review)"

    class Grade(models.TextChoices):
        MUMTAZ = "A", "A - Mumtaz (excellent)"
        JAYYID_JIDDAN = "B", "B - Jayyid jiddan (very good)"
        JAYYID = "C", "C - Jayyid (good)"
        REPEAT = "D", "D - Repeat next session"

    PASSING_GRADES = (Grade.MUMTAZ, Grade.JAYYID_JIDDAN, Grade.JAYYID)

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField(default=timezone.localdate)
    kind = models.CharField(max_length=3, choices=Kind.choices, default=Kind.ZIYADAH)
    surah = models.ForeignKey(Surah, on_delete=models.PROTECT)
    ayah_start = models.PositiveSmallIntegerField()
    ayah_end = models.PositiveSmallIntegerField()
    grade = models.CharField(max_length=1, choices=Grade.choices)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_sessions"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["student", "date"])]

    def __str__(self):
        return f"{self.student.name} - {self.surah.name} {self.ayah_start}-{self.ayah_end} ({self.date})"

    @property
    def ayah_total(self):
        return self.ayah_end - self.ayah_start + 1

    @property
    def passed(self):
        return self.grade in self.PASSING_GRADES

    def clean(self):
        errors = {}
        if self.ayah_start is not None and self.ayah_start < 1:
            errors["ayah_start"] = "Ayah numbers start at 1."
        if (
            self.ayah_start is not None
            and self.ayah_end is not None
            and self.ayah_end < self.ayah_start
        ):
            errors["ayah_end"] = "End ayah must be greater than or equal to start ayah."
        if self.surah_id and self.ayah_end and self.ayah_end > self.surah.ayah_count:
            errors["ayah_end"] = (
                f"Surah {self.surah.name} only has {self.surah.ayah_count} ayahs."
            )
        if self.date and self.date > timezone.localdate():
            errors["date"] = "Session date cannot be in the future."
        if errors:
            raise ValidationError(errors)
