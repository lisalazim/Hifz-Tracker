from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import SessionForm
from .models import Halaqah, Session, Student, Surah

INACTIVE_AFTER_DAYS = 7


def visible_halaqahs(user):
    """Staff see every halaqah; a mentor sees only the circles they lead."""
    qs = Halaqah.objects.select_related("mentor")
    return qs if user.is_staff else qs.filter(mentor=user)


def get_student_for(user, pk):
    student = get_object_or_404(Student.objects.select_related("halaqah"), pk=pk)
    if not (user.is_staff or student.halaqah.mentor_id == user.id):
        raise PermissionDenied
    return student


@login_required
def dashboard(request):
    halaqahs = visible_halaqahs(request.user).prefetch_related(
        Prefetch("students", queryset=Student.objects.filter(is_active=True))
    )
    cutoff = timezone.localdate() - timedelta(days=INACTIVE_AFTER_DAYS)
    groups, needs_attention = [], []
    for h in halaqahs:
        rows = []
        for s in h.students.all():
            last = s.last_session()
            row = {"student": s, "percent": s.progress_percent(), "last": last}
            rows.append(row)
            if last is None or last.date < cutoff:
                needs_attention.append(row)
        rows.sort(key=lambda r: -r["percent"])
        groups.append({"halaqah": h, "rows": rows})
    return render(
        request,
        "tracker/dashboard.html",
        {"groups": groups, "needs_attention": needs_attention, "days": INACTIVE_AFTER_DAYS},
    )


@login_required
def student_detail(request, pk):
    student = get_student_for(request.user, pk)
    return render(
        request,
        "tracker/student_detail.html",
        {
            "student": student,
            "percent": student.progress_percent(),
            "by_surah": student.progress_by_surah(Surah.objects.all()),
            "sessions": student.sessions.select_related("surah")[:20],
        },
    )


@login_required
def session_create(request, pk):
    student = get_student_for(request.user, pk)
    form = SessionForm(request.POST or None)
    if request.method == "POST":
        # Attach the fields the user does not type, so model.clean() sees them.
        form.instance.student = student
        form.instance.recorded_by = request.user
        if form.is_valid():
            form.save()
            messages.success(request, f"Session saved for {student.name}.")
            return redirect("tracker:student_detail", pk=student.pk)
    return render(request, "tracker/session_form.html", {"form": form, "student": student})
