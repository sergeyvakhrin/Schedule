from django.contrib import admin

from mailing.models import StaffPerson, Discipline, Student, GroupStudents, Audience, General, DataSchedule


@admin.register(StaffPerson)
class StaffPersonAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'salary', 'is_active')


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description', 'price', 'is_active')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'discount', 'is_active')


@admin.register(GroupStudents)
class GroupStudentsAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'discount', 'is_active')


@admin.register(Audience)
class AudienceAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'is_active')


@admin.register(General)
class GeneralAdmin(admin.ModelAdmin):
    list_display = ('id', 'date_time', 'discipline', 'description', 'staffPerson', 'audience', 'student', 'groupstudents', 'price', 'is_active')


@admin.register(DataSchedule)
class DataSchedule(admin.ModelAdmin):
    list_display = ('id', 'date_schedule', 'time_schedule', 'general')
