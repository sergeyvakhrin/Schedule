from django.contrib import admin

from mailing.models import StaffPerson, Discipline, Student, GroupStudents, Audience, Lesson, DateSchedule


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


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('id', 'date_lesson', 'time_lesson', 'discipline', 'description', 'staffPerson', 'audience', 'student', 'groupstudents', 'price', 'is_active')


@admin.register(DateSchedule)
class DateSchedule(admin.ModelAdmin):
    list_display = ('id', 'date_schedule', 'time_schedule', DateSchedule.get_lesson)
    ordering = ('-date_schedule', '-time_schedule')
