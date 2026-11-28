from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Halaqah, Session, Student, Surah

User = get_user_model()


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.mentor = User.objects.create_user("mentor_a", password="pw")
        cls.other = User.objects.create_user("mentor_b", password="pw")
        cls.halaqah = Halaqah.objects.create(name="Halaqah A", mentor=cls.mentor)
        cls.other_halaqah = Halaqah.objects.create(name="Halaqah B", mentor=cls.other)
        cls.student = Student.objects.create(student_id="001", name="Aisyah", halaqah=cls.halaqah)
        cls.outsider = Student.objects.create(student_id="002", name="Fatimah", halaqah=cls.other_halaqah)
        cls.nas = Surah.objects.get(number=114)  # 6 ayahs
        cls.falaq = Surah.objects.get(number=113)  # 5 ayahs

    def session(self, **kw):
        data = dict(student=self.student, surah=self.nas, ayah_start=1, ayah_end=6,
                    grade=Session.Grade.MUMTAZ, recorded_by=self.mentor)
        data.update(kw)
        return Session(**data)


class ReferenceDataTests(TestCase):
    def test_juz_amma_loaded(self):
        self.assertEqual(Surah.objects.count(), 37)
        self.assertEqual(sum(s.ayah_count for s in Surah.objects.all()), 564)


class ValidationTests(BaseData):
    def test_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            self.session(ayah_start=5, ayah_end=2).full_clean()

    def test_ayah_beyond_surah_rejected(self):
        with self.assertRaises(ValidationError):
            self.session(ayah_end=7).full_clean()  # An-Nas has 6

    def test_future_date_rejected(self):
        with self.assertRaises(ValidationError):
            self.session(date=timezone.localdate() + timedelta(days=1)).full_clean()

    def test_valid_session_passes(self):
        self.session().full_clean()


class ProgressTests(BaseData):
    def test_overlapping_sessions_not_double_counted(self):
        self.session(ayah_start=1, ayah_end=4).save()
        self.session(ayah_start=3, ayah_end=6).save()
        self.assertEqual(len(self.student.memorized_ayahs()), 6)

    def test_failed_grade_and_review_do_not_count(self):
        self.session(grade=Session.Grade.REPEAT).save()
        self.session(surah=self.falaq, ayah_end=5, kind=Session.Kind.MURAJAAH).save()
        self.assertEqual(len(self.student.memorized_ayahs()), 0)

    def test_progress_percent(self):
        self.session().save()  # 6 of 564
        self.assertEqual(self.student.progress_percent(), round(100 * 6 / 564))


class PermissionTests(BaseData):
    def test_login_required(self):
        resp = self.client.get(reverse("tracker:dashboard"))
        self.assertEqual(resp.status_code, 302)

    def test_mentor_sees_only_own_halaqah(self):
        self.client.login(username="mentor_a", password="pw")
        resp = self.client.get(reverse("tracker:dashboard"))
        self.assertContains(resp, "Aisyah")
        self.assertNotContains(resp, "Fatimah")

    def test_mentor_cannot_open_other_student(self):
        self.client.login(username="mentor_a", password="pw")
        resp = self.client.get(reverse("tracker:student_detail", args=[self.outsider.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_create_session_via_form(self):
        self.client.login(username="mentor_a", password="pw")
        url = reverse("tracker:session_create", args=[self.student.pk])
        resp = self.client.post(url, {
            "date": timezone.localdate().isoformat(), "kind": "ZIY",
            "surah": self.nas.pk, "ayah_start": 1, "ayah_end": 6, "grade": "A", "notes": "",
        })
        self.assertRedirects(resp, reverse("tracker:student_detail", args=[self.student.pk]))
        s = Session.objects.get()
        self.assertEqual(s.recorded_by, self.mentor)

    def test_form_shows_error_for_invalid_range(self):
        self.client.login(username="mentor_a", password="pw")
        url = reverse("tracker:session_create", args=[self.student.pk])
        resp = self.client.post(url, {
            "date": timezone.localdate().isoformat(), "kind": "ZIY",
            "surah": self.nas.pk, "ayah_start": 1, "ayah_end": 9, "grade": "A",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "only has 6 ayahs")
        self.assertEqual(Session.objects.count(), 0)
