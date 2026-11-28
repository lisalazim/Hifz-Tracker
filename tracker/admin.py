from django.contrib import admin

from .models import Halaqah, Session, Student, Surah


@admin.register(Surah)
class SurahAdmin(admin.ModelAdmin):
    list_display = ("number", "name", "ayah_count")


@admin.register(Halaqah)
class HalaqahAdmin(admin.ModelAdmin):
    list_display = ("name", "mentor")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("name", "student_id", "halaqah", "is_active")
    list_filter = ("halaqah", "is_active")
    search_fields = ("name", "student_id")


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("date", "student", "kind", "surah", "ayah_start", "ayah_end", "grade")
    list_filter = ("kind", "grade", "student__halaqah")
    date_hierarchy = "date"
    autocomplete_fields = ("student",)
