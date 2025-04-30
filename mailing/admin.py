from django.contrib import admin

from mailing.forms import AdminLessonForm
from mailing.models import StaffPerson, Discipline, Student, GroupStudents, Audience, Lesson, SingUpLesson
from users.models import User


@admin.register(StaffPerson)
class StaffPersonAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description', 'salary', 'is_active')
    list_per_page = 20

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description', 'price', 'is_active')
    list_per_page = 20

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description', 'discount', 'is_active')
    list_per_page = 20

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


@admin.register(GroupStudents)
class GroupStudentsAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'discount', 'is_active')
    list_per_page = 20
    filter_horizontal = ['users'] # TODO: выдавать только студентов

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


@admin.register(Audience)
class AudienceAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'discipline', 'description', 'is_active')

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    form = AdminLessonForm # TODO: разделить на AdminLessonFormCreate и AdminLessonFormUpdate что бы не было конфликта создания и редактирования при валидации полей
    list_display = ('id', 'date_lesson', 'time_lesson', 'discipline', 'description', 'staffPerson', 'audience', 'price', 'is_active') # TODO: добавить вывод списков ManyToMany 'student', 'groupstudents'
    ordering = ('-date_lesson', '-time_lesson')
    filter_horizontal = ['student', 'groupstudents']
    actions = ['set_is_active', 'del_all_lesson']
    list_per_page = 20

    @admin.action(description='Удалить все уроки')
    def del_all_lesson(self, request, queryset):
        """ Логика дополнительного действия """
        count = Lesson.objects.all().delete()
        self.message_user(request, f'Изменено {count} записей')

    # def delete_queryset(self, request, queryset):
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)

    @admin.action(description='Сделать Не пройденным')
    def set_is_active(self, request, queryset):
        """ Логика дополнительного действия """
        count = queryset.update(is_active=False)
        self.message_user(request, f'Изменено {count} записей')


@admin.register(SingUpLesson)
class SingUpLessonAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'guest', 'phone', 'discipline', 'date_lesson', 'time_lesson', 'description', 'is_active')
    list_per_page = 20















################# СТАРОЕ #########################

# def save_model(self, request, obj, form, change):
#     """
    #     При создании урока или обновлении даты и времени, обновляется слот расписания
    #     """
    #     new_lesson_date = obj.date_lesson
    #     new_lesson_time = obj.time_lesson
    #
    #     if "date_lesson" in form.changed_data or "time_lesson" in form.changed_data:
    #         old_lesson_date = new_lesson_date
    #         old_lesson_time = new_lesson_time
    #         if "date_lesson" in form.changed_data:
    #             old_lesson_date = form.initial.get('date_lesson')
    #         if "time_lesson" in form.changed_data:
    #             old_lesson_time = form.initial.get('time_lesson')
    #         change_slot(obj, new_lesson_date, new_lesson_time, old_lesson_date, old_lesson_time)
    #         return super().save_model(request, obj, form, change)
    #
    #     return super().save_model(request, obj, form, change)


# @admin.register(DateSchedule)
# class DateSchedule(admin.ModelAdmin):
#     list_display = ('id', 'date_schedule', 'time_schedule', 'is_active', DateSchedule.get_lesson)
#     ordering = ('-date_schedule', '-time_schedule')
#     # filter_horizontal = ['lesson_list']
#
#     def delete_queryset(self, request, queryset):
#         """ Делаем Слое не активным при попытке его удаления """
#         queryset.update(is_active=False)
#
#     def get_readonly_fields(self, request, obj=None):
#         """ Делаем поля только для чтения, если просмотр """
#         if obj:
#             return self.readonly_fields + ('id', 'date_schedule', 'time_schedule', 'lesson_list')
#         return self.readonly_fields
#
#     def has_add_permission(self, request, obj=None):
#         """ Запрет добавления Слота """
#         return False
#
