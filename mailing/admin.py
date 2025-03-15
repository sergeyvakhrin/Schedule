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
    list_display = ('id', 'date_schedule', 'time_schedule', 'is_active', DateSchedule.get_lesson)
    ordering = ('-date_schedule', '-time_schedule')

    def delete_queryset(self, request, queryset):
        """ Делаем Слое не активным при попытке его удаления """
        queryset.update(is_active=False)

    def get_readonly_fields(self, request, obj=None):
        """ Делаем поля только для чтения, если просмотр """
        if obj:
            return self.readonly_fields + ('id', 'date_schedule', 'time_schedule')
        return self.readonly_fields

    # TODO: Добавить запрет на создание слота. Убрать кнопку.