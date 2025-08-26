from calendar import Calendar
from collections import defaultdict
from datetime import datetime, timedelta

import requests
from celery import shared_task
from dateutil.relativedelta import relativedelta

from django.core.cache import cache
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse_lazy

from balance.models import ConfigSchool
from balance.services import create_balance, delete_balance_period_lesson
from config import settings
from config.settings import ADMIXTURE_SIZE

from mailing.models import Lesson, StaffPerson, Audience, Student, GroupStudents, CHOICES_TIME_LESSON, \
    CHOICES_PERIOD_LESSON, ReportLesson, Discipline
import smtplib

from users.models import User

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from io import BytesIO


def clean_lessonform_create(self, date_control=False):
    """ Подготовка данных на валидацию при создании одного урока для выдачи ошибки в форму """
    if not date_control:
        date_control = self.cleaned_data['date_lesson']
    time_control = self.cleaned_data['time_lesson']
    audience_control = self.cleaned_data['audience']
    staffPerson = self.cleaned_data['staffPerson']

    if staffPerson:
        if staffPerson.start_time is None:
            staffPerson.start_time = CHOICES_TIME_LESSON[1]
        if staffPerson.stop_time is None:
            staffPerson.stop_time = CHOICES_TIME_LESSON[-1]
        print(staffPerson.start_time, '-', staffPerson.stop_time, '/', self.time_slot)

        if self.time_slot < staffPerson.start_time or self.time_slot > staffPerson.stop_time:
            return False, f'Выбранный преподаватель в это время не работает!'

    student_list = self.cleaned_data.get('student')
    group_list = self.cleaned_data.get('groupstudents')
    control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list)
    return control_ok, message_mistake


def validata_lesson_period(self, date_control=False):
    """ Подготовка данных на валидацию при создании периодических уроков """
    if not date_control:
        date_control = self.object.date_lesson
    time_control = self.object.time_lesson
    audience_control = self.object.audience
    staffPerson = self.object.staffPerson
    student_list = self.object.student.all()
    group_list = self.object.groupstudents.all()
    control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list)
    return control_ok, message_mistake


def get_data_to_lesson_validata(self):
    """ Получение данных для проверки возможности изменения урока """
    date_control_str = self.data.get('date_lesson')
    date_control = datetime.strptime(date_control_str, '%Y-%m-%d').date()

    time_control_str = self.data.get('time_lesson')
    time_control = datetime.strptime(time_control_str, '%H:%M:%S').time()

    audience_list_str = self.data.getlist('audience')
    if audience_list_str == ['']:
        audience_list_str = 0
        audience_control = Audience.objects.filter(pk=audience_list_str).first()
    else:
        audience_list_str = map(int, audience_list_str)
        audience_control = Audience.objects.filter(pk__in=audience_list_str).first()

    staffPerson_list_str = self.data.getlist('staffPerson')
    if staffPerson_list_str == ['']:
        staffPerson_list_str = 0
        staffPerson = StaffPerson.objects.filter(pk=staffPerson_list_str).first()
    else:
        staffPerson_list_str = map(int, staffPerson_list_str)
        staffPerson = StaffPerson.objects.filter(pk__in=staffPerson_list_str).first()


    student_list_str = self.data.getlist('student')
    student_list = list(map(int, student_list_str))
    student_list = Student.objects.filter(pk__in=student_list)

    group_list_str = self.data.getlist('groupstudents')
    group_list = list(map(int, group_list_str))
    group_list = GroupStudents.objects.filter(pk__in=group_list)

    return date_control, time_control, audience_control, staffPerson, student_list, group_list


def lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list):
    """ Проверяем свободна ли аудитория, преподаватели, группа или ученик. """
    audience_count = Audience.objects.all().count()
    # audience_count_free = Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control, audience=None).count()
    lesson_list = Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control)
    lesson_count = lesson_list.count()

    if audience_control:
        if audience_count <= lesson_count:
            return False, f"{date_control} {time_control}: В это время все аудитории заняты! Выберите другое время."
        elif lesson_list.filter(date_lesson=date_control, time_lesson=time_control, audience=audience_control).exists() and audience_control:
            return False, f"{date_control} {time_control}: Аудитория {audience_control.name} в это время занята! Выберите другую аудиторию или другое время."

    if staffPerson:
        if lesson_list.filter(date_lesson=date_control, time_lesson=time_control, staffPerson=staffPerson).exists() and staffPerson:
            return False, f"{date_control} {time_control}: Преподаватель {staffPerson.name} в это время занят! Выберите другого преподавателя или другое время."

    if student_list:
        for student in student_list:
            for group in group_list:
                students_in_group_list = group.users.values_list('id', flat=True)
                if student.name.pk in list(students_in_group_list):
                    return False, f"Ученик {student.name} в составе группы, которую поставили в этот урок! Уберите ученика из урока, так как он уже будет с группой на создаваемом уроке."
            if lesson_list.filter(date_lesson=date_control, time_lesson=time_control, student=student).exists():
                return False, f"{date_control} {time_control}: Ученик {student.name} в это время уже учится! Выберите другое время."

    if group_list:
        for group in group_list:
            if lesson_list.filter(date_lesson=date_control, time_lesson=time_control, groupstudents=group).exists():
                return False, f"{date_control} {time_control}: Группа {group.name} в это время уже учится! Выберите другое время."

    for lesson in lesson_list:
        for group in lesson.groupstudents.all():
            users = group.users.all()
            for student in student_list:
                if student.name in users:
                    return False, f"{date_control} {time_control}: Ученик {student.name} в это время уже учится с группой {group.name}! Выберите другое время."
    return True, 0


####################################### Формирование основного расписания ####################################################


def get_month_year(date_form):
    """ Получаем месяц и год для расписания """
    if date_form and date_form != 'Время':
        date_form = date_form.replace(' ', '')
        date_form = date_form.replace('.', '')
        date_form = date_form.replace('-', '')
        date_now = datetime.strptime(date_form, '%Y%m').date()
    else:
        date_now = datetime.now()
    day_date = date_now.day
    month = date_now.month
    year = date_now.year
    return day_date, month, year


def get_head_get_context_data(self, context, object_content):
    """ Получаем вводные данные для get_context_data(self, *, object_list=None, **kwargs) """
    date_form = self.request.GET.get('datepicker')
    if self.request.GET.get('datepicker') == '' or self.request.GET.get('datepicker') is None:
        date_start = datetime.now().date()
        context['datepicker'] = datetime.strftime(date_start, '%Y-%m')
    else:
        context['datepicker'] = date_form
    _, month, year = get_month_year(date_form)
    context['head_table'] = ['Время']
    context['time_slot'] = []
    context['head_content'] = object_content
    c = Calendar()
    for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
        context['head_table'].append(day_month.strftime('%d.%m.%Y'))
    return context, month, year


def get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=False):
    """ Формируем строки таблицы по временнЫм слотам. """

    # Низкоуровневое кеширование данных на Главной странице
    if not settings.CACHE_ENABLED:
        # Если кеширование выключено, получаем данные с базы
        context = get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, True)
        print("CACHE OFF")
        return context

    key_lessons = f'key_lessons_{auth_user}{month}{year}_{hash(tuple(queryset_db))}'
    # Получаем данные по ключу
    time_slot = cache.get(key_lessons)
    if time_slot is None:
        print("Получаем из базы")

        context = get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, True)

        # Записываем данные с ключом
        cache.set(key_lessons, context['time_slot'])

        return context
    context['time_slot'] = time_slot
    return context


# def get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, btn_add): # !!!!!!!!!!! Выполнение 31 секунда при полдной загрузке расписания
#     """ Для кэширования """
#     start_time = datetime.now()
#     add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user)
#
#     count_audience = Audience.objects.filter().count()
#     c = Calendar()
#     for time_slots in CHOICES_TIME_LESSON:
#         time_slot = time_slots[1]
#         if time_slot == '------':
#             continue
#         temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
#         for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
#             lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot)
#             if lesson_in_date_timeslot:
#                 lessons_list_name = []
#                 for lesson in lesson_in_date_timeslot:
#
#                     color_type = 'outline-' if lesson.is_active else ''
#                     if lesson.audience:
#                         color = lesson.audience.color
#                         text_color = 'color: black;' if lesson.audience.color == 'light' else ''
#                     else:
#                         text_color = ''
#                         color = 'dark'
#
#                     add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user, lesson)
#
#                     slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                     lessons_list_name.append(slot)
#                 if btn_add and add_lesson:
#                     lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                     if count_audience > lesson_list_slot:
#                         discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                         lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
#                 temp_list.append('\n'.join(lessons_list_name))
#             else:
#                 lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                 if count_audience <= lesson_list_slot:
#                     temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
#                 else:
#                     discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                     temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
#         context['time_slot'].append(temp_list)
#     stop_time = datetime.now()
#     print('Время создания расписания:', stop_time - start_time)
#     return context


# def get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, btn_add): # !!!!!!!!!!! Выполнение 6,5 секунды при полной загрузке расписания
#     """ Для кэширования """
#     start_time = datetime.now()
#
#     # Включить, если запретить студентам смотреть детали всех уроков, даже своих
#     # add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user)
#
#     lessons_all = Lesson.objects.all()
#
#     count_audience = Audience.objects.filter().count()
#     c = Calendar()
#
#     # TODO: Расширить модель Lesson, записать туда права пользователя. Этим исключается получение прав в цикле.
#
#     # start_time_test = datetime.now()
#     # stop_time_test = datetime.now()
#     # print('TEST_TIME:', stop_time_test - start_time_test)
#
#     for time_slots in CHOICES_TIME_LESSON:
#         time_slot = time_slots[1]
#         if time_slot == '------':
#             continue
#         temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
#
#
#         for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
#             lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot) # Нулевые потери
#
#             # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count() # Минимальные потери 0,001 секунды на итерацию 360 итераций
#             lesson_list_slot = lessons_all.filter(date_lesson=day_month, time_lesson=time_slot).count()
#
#             # Проверяет конкретный урок. Если студент присутствует в уроке, то он может зайти и посмотреть детали, если нет, то не может смотреть детали
#             add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user, lesson_in_date_timeslot.first()) # Потери ~3,5 секунды!!!!!!!!!!!!!
#
#             if lesson_in_date_timeslot:
#                 lessons_list_name = []
#                 # next(lesson_in_date_timeslot.iterator())
#                 for lesson in lesson_in_date_timeslot: # Весь блок занимает 0,007 сек на итерацию, 360 итераций!!!!!!!!!!!!!!!!!!!!!
#
#                     color_type = 'outline-' if lesson.is_active else ''
#                     if lesson.audience:
#                         color = lesson.audience.color
#                         text_color = 'color: black;' if lesson.audience.color == 'light' else ''
#                     else:
#                         text_color = ''
#                         color = 'dark'
#
#                     slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                     lessons_list_name.append(slot)
#
#                 if btn_add and add_lesson:
#                     # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                     if count_audience > lesson_list_slot:
#                         discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                         lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
#                 temp_list.append('\n'.join(lessons_list_name))
#
#             else:
#                 # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                 if count_audience <= lesson_list_slot:
#                     temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
#                 else:
#                     discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                     temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
#
#         context['time_slot'].append(temp_list)
#     stop_time = datetime.now()
#     print('Время создания расписания:', stop_time - start_time)
#     return context


def get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, btn_add):
    """ Для кэширования """
    start_time = datetime.now()

    lessons_all = queryset_db

    count_audience = Audience.objects.filter().count()
    c = Calendar()

    # TODO: Расширить модель Lesson, записать туда права пользователя. Этим исключается получение прав в цикле.
    # TODO: Это работает, но это плохая идея!!! Нужно через сессию переделать!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    queryset_db = perms_user_validate_v2(auth_user, queryset_db)

    # start_time_test = datetime.now()
    # stop_time_test = datetime.now()
    # print('TEST_TIME:', stop_time_test - start_time_test)

    for time_slots in CHOICES_TIME_LESSON:
        time_slot = time_slots[1]
        if time_slot == '------':
            continue
        temp_list = [f'<p class="text-info text-center">{time_slot}</p>']

        for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
            lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot) # Нулевые потери

            lesson_list_slot = lessons_all.filter(date_lesson=day_month, time_lesson=time_slot).count()

            if lesson_in_date_timeslot:
                lessons_list_name = []
                # next(lesson_in_date_timeslot.iterator())
                for lesson in lesson_in_date_timeslot: # Весь блок занимает 0,007 сек на итерацию, 360 итераций!!!!!!!!!!!!!!!!!!!!!
                    if lesson.discipline is not None:
                        color_type = 'outline-' if lesson.is_active else ''
                        if lesson.audience:
                            color = lesson.audience.color
                            text_color = 'color: black;' if lesson.audience.color == 'light' else ''
                        else:
                            text_color = ''
                            color = 'dark'

                        # slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
                        slot = f'<a style="{text_color}height:;width:80px;{color}" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
                        lessons_list_name.append(slot)

                if btn_add and lesson.add_lesson:
                    # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
                    if count_audience > lesson_list_slot:
                        discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
                        lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
                temp_list.append('\n'.join(lessons_list_name))

            else:
                # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
                if count_audience <= lesson_list_slot:
                    temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
                else:
                    _, disabled_true, _ = perms_user_validate(auth_user)
                    discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
                    temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')

        context['time_slot'].append(temp_list)
    stop_time = datetime.now()
    print('Время создания расписания:', stop_time - start_time)
    return context


# def get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, btn_add):
#     """ Формирование расписания """
#
#     item_start_time = datetime.now()
#     list_of_dicts = list(queryset_db.values(
#         'id',
#         'date_lesson',
#         'time_lesson',
#         'period',
#         'discipline__id',
#         'discipline__name',
#         'description',
#         'staffPerson__id',
#         'staffPerson__name',
#         'audience__id',
#         'audience__name',
#         'price',
#         'is_active',
#         'add_lesson',
#         'disabled_true',
#         'change_disabled_true',
#     ))
#     # print(list_of_dicts)
#
#     [print(item) for item in list_of_dicts if str(item['date_lesson']) == '2025-06-10' and str(item['time_lesson']) == '10:00:00']
#
#     item_stop_time = datetime.now()
#     print("ITEM TIME:", item_stop_time - item_start_time)
#
#
#     start_time = datetime.now()
#
#     add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user)
#
#     # lessons_all = Lesson.objects.filter(date_lesson__year=year).filter(date_lesson__month=month)
#
#     # Стало (объединенный фильтр + prefetch_related)
#     # lessons_all = queryset_db.filter(date_lesson__year=year, date_lesson__month=month).select_related(
#     #     'discipline', 'staffPerson', 'audience').prefetch_related('student', 'groupstudents')
#     lessons_all = queryset_db
#
#     count_audience = Audience.objects.count() if Audience.objects.all().exists() else []
#
#     c = Calendar()
#     day_in_month = [x for x in c.itermonthdates(year, month) if x.month == month]
#
#     # TODO: Расширить модель Lesson, записать туда права пользователя. Этим исключается получение прав в цикле.
#     # TODO: Это работает, но это плохая идея!!! Нужно через сессию переделать!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
#     # TODO: Вернулся к запросу прав в цикле на каждый урок. Отнимает доли секунды - не заметно даже.
#     # queryset_db = perms_user_validate_v2(auth_user, queryset_db)
#
#     # _, disabled_true, _ = perms_user_validate(auth_user)
#
#     # start_time_test = datetime.now()
#     # stop_time_test = datetime.now()
#     # print('TEST_TIME:', stop_time_test - start_time_test)
#
#     for time_slots in CHOICES_TIME_LESSON:
#         time_slot = time_slots[1]
#         if time_slot == '------':
#             continue
#         temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
#
#         for day_month in day_in_month:
#             lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot) # Нулевые потери
#
#             lesson_list_slot = lessons_all.filter(date_lesson=day_month, time_lesson=time_slot).count()
#
#             if lesson_in_date_timeslot:
#                 lessons_list_name = []
#                 # next(lesson_in_date_timeslot.iterator())
#                 for lesson in lesson_in_date_timeslot: # Весь блок занимает 0,007 сек на итерацию, 360 итераций!!!!!!!!!!!!!!!!!!!!!
#
#                     if lesson.discipline is not None:
#                         color_type = 'outline-' if lesson.is_active else ''
#                         if lesson.audience:
#                             color = lesson.audience.color
#                             text_color = 'color: black;' if lesson.audience.color == 'light' else ''
#                         else:
#                             text_color = ''
#                             color = 'dark'
#
#                         add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user, lesson)
#
#                         # slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                         slot = f'<a style="{text_color}height:;width:80px;{color}" type="button" class="btn btn-sm btn-{color_type}{color} {change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                         lessons_list_name.append(slot)
#
#
#                 if btn_add and add_lesson:
#                     # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                     if count_audience > lesson_list_slot:
#                         discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                         lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
#                 temp_list.append('\n'.join(lessons_list_name))
#
#             else:
#                 # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                 if count_audience <= lesson_list_slot:
#                     temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
#                 else:
#                     # _, disabled_true, _ = perms_user_validate(auth_user)
#                     discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                     temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
#
#         context['time_slot'].append(temp_list)
#     stop_time = datetime.now()
#     print('Время создания расписания:', stop_time - start_time)
#     return context



# def get_content_if_cache(auth_user, context, month, year, queryset_db, object_content, btn_add):
#     """ Для кэширования """
#     start_time = datetime.now()
#
#     # lessons_all = Lesson.objects.filter(date_lesson__year=year).filter(date_lesson__month=month)
#
#     # Стало (объединенный фильтр + prefetch_related)
#     # lessons_all = queryset_db.filter(date_lesson__year=year, date_lesson__month=month).select_related(
#     #     'discipline', 'staffPerson', 'audience').prefetch_related('student', 'groupstudents')
#     lessons_all = queryset_db
#
#     count_audience = Audience.objects.count() if Audience.objects.all().exists() else []
#
#     c = Calendar()
#     day_in_month = [x for x in c.itermonthdates(year, month) if x.month == month]
#
#     # TODO: Расширить модель Lesson, записать туда права пользователя. Этим исключается получение прав в цикле.
#     # TODO: Это работает, но это плохая идея!!! Нужно через сессию переделать!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!В
#     queryset_db = perms_user_validate_v2(auth_user, queryset_db)
#
#     _, disabled_true, _ = perms_user_validate(auth_user)
#
#     # start_time_test = datetime.now()
#     # stop_time_test = datetime.now()
#     # print('TEST_TIME:', stop_time_test - start_time_test)
#
#     for time_slots in CHOICES_TIME_LESSON:
#         time_slot = time_slots[1]
#         if time_slot == '------':
#             continue
#         temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
#
#         for day_month in day_in_month:
#             lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot) # Нулевые потери
#
#             lesson_list_slot = lessons_all.filter(date_lesson=day_month, time_lesson=time_slot).count()
#
#             if lesson_in_date_timeslot:
#                 lessons_list_name = []
#                 # next(lesson_in_date_timeslot.iterator())
#                 for lesson in lesson_in_date_timeslot: # Весь блок занимает 0,007 сек на итерацию, 360 итераций!!!!!!!!!!!!!!!!!!!!!
#                     if lesson.discipline is not None:
#                         color_type = 'outline-' if lesson.is_active else ''
#                         if lesson.audience:
#                             color = lesson.audience.color
#                             text_color = 'color: black;' if lesson.audience.color == 'light' else ''
#                         else:
#                             text_color = ''
#                             color = 'dark'
#
#                         # slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                         slot = f'<a style="{text_color}height:;width:80px;{color}" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
#                         lessons_list_name.append(slot)
#
#                 if btn_add and lesson.add_lesson:
#                     # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                     if count_audience > lesson_list_slot:
#                         discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                         lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
#                 temp_list.append('\n'.join(lessons_list_name))
#
#             else:
#                 # lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
#                 if count_audience <= lesson_list_slot:
#                     temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
#                 else:
#                     # _, disabled_true, _ = perms_user_validate(auth_user)
#                     discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None, None
#                     temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
#
#         context['time_slot'].append(temp_list)
#     stop_time = datetime.now()
#     print('Время создания расписания:', stop_time - start_time)
#     return context


def get_content_else(auth_user, context, month, year, object_content=None):
    """ Формируем пустое расписание """

    _, disabled_true, _ = perms_user_validate(auth_user)

    c = Calendar()
    for time_slot in CHOICES_TIME_LESSON:
        time_slot = time_slot[1]
        if time_slot == '------':
            continue
        temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
        for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
            discipline, description, staffPerson, audience, student, groupstudents, price, is_active = get_discipline(object_content), None, get_staff(object_content), get_audience(object_content), get_student(object_content), get_group(object_content), None,None
            temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
        context['time_slot'].append(temp_list)
    return context


################################# Формирование дневного расписания #################################################


def get_day_content(auth_user, context, day_slot, queryset_db):
    """ Формирует данные для дневного расписания """

    start_time = datetime.now()

    # perms_user_validate_v2(auth_user, queryset_db)

    audience_db = Audience.objects.all() if Audience.objects.all().exists() else []

    context['time_slot'] = []
    lesson_in_date_timeslot = queryset_db
    if lesson_in_date_timeslot.exists():
        for audience_slot in audience_db:
            temp_list = [audience_slot.name]
            if len(temp_list) == 1:
                temp_list.append(f'<p>Дисциплина\nПреподаватель\nУченик</p>')
            for time_slots in CHOICES_TIME_LESSON:
                time_slot = time_slots[1]
                if time_slot == '------':
                    continue
                lessons = lesson_in_date_timeslot.filter(time_lesson=time_slot, audience=audience_slot)
                if lessons:
                    lesson = lessons[0]   # TODO: добавить проверку, что всего один урок

                    color_type = 'outline-' if lesson.is_active else ''
                    if lesson.audience:
                        color = lesson.audience.color
                        text_color = 'color: black;' if lesson.audience.color == 'light' else ''
                    else:
                        text_color = ''
                        color = 'dark'

                    student_group_list = get_student_group_list(lesson)
                    staff_person = get_staff_person(lesson)

                    add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user, lesson)

                    # slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {lesson.change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}<br>{staff_person[:7]}<br>{student_group_list[:7]}</a>'
                    slot = f'<a style="{text_color}height:;width:80px;{color}" type="button" class="btn btn-sm btn-{color_type}{color} {change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}<br>{staff_person[:7]}<br>{student_group_list[:7]}</a>'
                    temp_list.append(slot)
                else:

                    _, disabled_true, _ = perms_user_validate(auth_user)

                    discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, get_staff(auth_user), get_audience(audience_slot), None, None, None, None
                    temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
            context['time_slot'].append(temp_list)

    else:
        for audience_slot in audience_db:
            temp_list = [audience_slot.name]
            if len(temp_list) == 1:
                temp_list.append('Дисциплина\nПреподаватель\nУченик')
            for time_slots in CHOICES_TIME_LESSON:
                time_slot = time_slots[1]
                if time_slot == '------':
                    continue

                _, disabled_true, _ = perms_user_validate(auth_user)

                discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, get_staff(auth_user), get_audience(audience_slot), None, None, None, None
                temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
            context['time_slot'].append(temp_list)
    stop_time = datetime.now()
    print('Время создания расписания:', stop_time - start_time)
    return context




########################################### Получение всякого для расписния #########################################################



def perms_user_validate(auth_user, lesson=None):
    """ Проверка прав пользователей """
    #
    # Если передавать урок для получения прав, а не обновлять базу для каждого пользователя!!!
    # Тут есть проблема!!! Выполняется данная функция 0,015 сек!!! Казало бы быстро. Но если помножить на кол-во
    # вызовов её при полной загрузке расписания, а это ~1800 итераций, получаем ~30 СЕКУНД на формирование расписания!!!
    #
    #

    for_start_time = datetime.now()
    if auth_user.has_perm('mailing.add_lesson'):
        add_lesson = True
        disabled_true = ''
    else:
        add_lesson = False
        disabled_true = 'disabled'

    if auth_user.has_perm('mailing.change_lesson'):
        change_disabled_true = ''
    else:
        change_disabled_true = 'disabled'

    if lesson:
        stud = []
        students = lesson.student.all()
        if students:
            students = students.values_list('name__pk', flat=True)
            stud.extend(students)

        groups = lesson.groupstudents.all()
        for group in groups:
            users = group.users.all()
            if users:
                users = users.values_list('pk', flat=True)
                stud.extend(users)

        if auth_user.pk in stud:
            change_disabled_true = ''

    for_stop_time = datetime.now()
    print('FOR TIME:', for_stop_time - for_start_time)
    return add_lesson, disabled_true, change_disabled_true


def perms_user_validate_v2(auth_user, queryset_db=None):
    """ Проверка прав пользователей """

    # Тут есть проблема ОДНОВРЕМЕННОГО нажатия на Расписание - перемешивание прав пользователей, так как база данных
    # обновляется не мгновенно. Так же, это сильно нагружает базу данных. Почему я так сделал? - Потому что расписание
    # формируется очень долго. При полной загрузке месяца, время формирования html кнопок составляет 4,5 секунды.
    # И есть на каждую кнопку запускать проверку прав пользователя на использование этой кнопки (урока),
    # а это при полной загрузке месяца ~1800 итераций, то еще увеличивается время формирования расписания.

    if queryset_db:

        if auth_user.has_perm('mailing.add_lesson'):
            add_lesson = True
            disabled_true = ''
        else:
            add_lesson = False
            disabled_true = 'disabled'

        if auth_user.has_perm('mailing.change_lesson'):
            change_disabled_true = ''
        else:
            change_disabled_true = 'disabled'

        queryset_db.update(add_lesson=add_lesson, disabled_true=disabled_true, change_disabled_true=change_disabled_true)

        # Студентам по умолчанию запрещено просматривать детали уроков. Но если студент в этом уроке, то позволяем заходить смотреть детали
        if auth_user.status == 'student':
            change_disabled_true = ''

            lessons_stud = queryset_db.filter(Q(student__name=auth_user) | Q(groupstudents__users=auth_user))
            lessons_stud.update(add_lesson=add_lesson, disabled_true=disabled_true, change_disabled_true=change_disabled_true)

    return queryset_db


def get_discipline(object_content):
    """ Получаем дисциплину для подстановки в поле при создании урока в расписании по дисциплине """
    if isinstance(object_content, Discipline):
        return object_content.pk
    return None


def get_audience(object_content):
    """ Получаем аудитория для подстановки в поле при создании урока в расписании по аудитории """
    if isinstance(object_content, Audience):
        return object_content.pk
    return None


def get_student(object_content):
    """ Получаем учащегося для подстановки в поле при создании урока в расписании по учащемуся """
    if isinstance(object_content, Student):
        return object_content.pk
    return None


def get_group(object_content):
    """ Получаем группу для подстановки в поле при создании урока в расписании по группам """
    if isinstance(object_content, GroupStudents):
        return object_content.pk
    return None


def get_staff(object_content):
    """ Получаем группу для подстановки в поле при создании урока в расписании по группам """
    if isinstance(object_content, StaffPerson):
        return object_content.pk
    return None



############################################################



def get_date_time_for_form_create(date_time_slot):
    """ Получаем дату и время из переданных параметров из html для создания урока """
    date_slot, time_slot, discipline, description, staffPerson, audience, student, groupstudents, price, is_active = date_time_slot.split('?')
    date_slot = date_slot if date_slot != 'None' else None
    time_slot = time_slot if time_slot != 'None' else None
    if date_slot and time_slot:
        date_time_slot = f'{date_slot} {time_slot}'
        date_time_slot = datetime.strptime(date_time_slot, '%Y-%m-%d %H:%M:%S')
        date_slot = date_time_slot.date()
        time_slot = date_time_slot.time()
    return date_slot, time_slot, discipline, description, staffPerson, audience, student, groupstudents, price, is_active


def get_student_group_list(lesson):
    """ Получает Урок. Отдает Первого учащегося для дневного расписания. Больше не лезет. """
    student_list = lesson.student.all()
    group_list = lesson.groupstudents.all()
    student_list = [student.name.last_name for student in student_list]
    group_list = [group.name for group in group_list]
    study_list = student_list + group_list
    if study_list:
        return str(study_list[0])[:8]
    return 'Нету'


def get_staff_person(lesson):
    """ Получает Урок. Отдает преподавателя для дневного расписания. """
    if lesson.staffPerson:
       return str(lesson.staffPerson)[:8]
    return 'Нету'


def get_email_config():
    from balance.models import ConfigSchool
    config = ConfigSchool.objects.first()
    if config:
        if config.password and config.smtp_server and config.port and config.username:
            backend = EmailBackend(
                host=config.smtp_server,
                port=config.port,
                username=config.username,
                password=config.password[:-ADMIXTURE_SIZE*2],
                use_tls=config.use_tls,
                use_ssl=config.use_ssl,
                fail_silently=False
            )
            return backend, config
    return None, None


########### ШТЭВМАН ВЛАДИМИР #############################

from django.core.mail import EmailMultiAlternatives, send_mail
from django.core.mail.backends.smtp import EmailBackend
def get_my_connection(backend=None, fail_silently=False, **kwds):
    """Load an email backend and return an instance of it.
    If backend is None (default), use settings.EMAIL_BACKEND.
    Both fail_silently and other keyword arguments are used in the
    constructor of the backend.
    """
    from django.apps import apps
    data_base_model = apps.get_model('app_name', 'model_name')
    email_settings = data_base_model.objects.filter(name="my_company").first()
    if email_settings:
        kwds["password"] = email_settings.password
    return EmailBackend(
        fail_silently=fail_silently, **kwds
    )
def send_my_mail(
    subject,
    message,
    from_email,
    recipient_list,
    fail_silently=False,
    auth_user=None,
    auth_password=None,
    connection=None,
    html_message=None,
):
    """
    Easy wrapper for sending a single message to a recipient list. All members
    of the recipient list will see the other recipients in the 'To' field.
    If from_email is None, use the DEFAULT_FROM_EMAIL setting.
    If auth_user is None, use the EMAIL_HOST_USER setting.
    If auth_password is None, use the EMAIL_HOST_PASSWORD setting.
    Note: The API for this method is frozen. New code wanting to extend the
    functionality should use the EmailMessage class directly.
    """
    connection = get_my_connection(
        fail_silently=fail_silently,
    )
    mail = EmailMultiAlternatives(
        subject, message, from_email, recipient_list, connection=connection
    )
    if html_message:
        mail.attach_alternative(html_message, "text/html")
    return mail.send()


########################### Рассылка сообщений об изменениях в расписании #############################################


def message_to_users(lessons, staffperson, student_list, group_list, type_do):
    """ Отправка сообщений в Телеграм """
    user_id_list_tg = get_list_unique_user_to_send_tg(staffperson, student_list, group_list)
    user_id_list_email = get_list_unique_user_to_send_email(staffperson, student_list, group_list)
    user_id_list_phone = get_list_unique_user_to_send_phone(staffperson, student_list, group_list)
    users_tg = User.objects.filter(pk__in=user_id_list_tg)
    users_email = User.objects.filter(pk__in=user_id_list_email)
    users_phone = User.objects.filter(pk__in=user_id_list_phone)

    message = ''
    for lesson in lessons:
        datetime_lesson_str = f'{lesson.date_lesson} {lesson.time_lesson}'
        datetime_lesson = datetime.strptime(datetime_lesson_str, '%Y-%m-%d %H:%M:%S')
        datetime_lesson = datetime_lesson.strftime("%d.%m.%Y %H:%M")
        staff = lesson.staffPerson if lesson.staffPerson else 'пока не назначен'

        if type_do == 0:
            message += f'Вам назначен урок по дисциплине {lesson.discipline} на {datetime_lesson}. Преподаватель {staff}.\n\n'
            print(message)
            print(lesson.student.all())
            print(lesson.groupstudents.all())
        else:
            message += f'Произошли изменения в уроке по дисциплине {lesson.discipline} на {datetime_lesson}. Преподаватель {staff}.\n\n'


    for user in users_tg:
        send_telegram(user.tg_id, message)
        print("Отправка Телеграм пользователю:", user, '/ tg_id:', user.tg_id)

    email_list = []
    for user in users_email:
        email_list.append(user.email)
        print("Отправка Емаил пользователю:", user, '/ email:', user.email)
    send_email.delay(email_list, message)

    for user in users_phone:
        send_phone(user.phone, message)
        print("Отправка СМС пользователю:", user, '/ phone:', user.phone)

    return True


def get_list_unique_user_to_send_phone(staffperson, student_list, group_list) -> list:
    """ Отдает список уникальных пользователе, которые хотят получать сообщения по смс """
    user_list = []
    if staffperson:
        if staffperson.name.phone_confirm:
            user_list = [staffperson.name.pk]

    temp_list = []
    for student in student_list:
        if student.name.phone and student.name.phone_confirm:
            temp_list.append(student.name.pk)
    user_list.extend(temp_list)

    temp_list = []
    for group in group_list:
        user_in_group = group.users.all()
        for user in user_in_group:
            if user.phone and user.phone_confirm:
                temp_list.append(user.pk)
        user_list.extend(temp_list)

    user_list = set(user_list)
    user_list = list(user_list)
    return user_list


def get_list_unique_user_to_send_email(staffperson, student_list, group_list) -> list:
    """ Отдает список уникальных пользователе, которые хотят получать сообщения на email """
    user_list = []
    if staffperson:
        if staffperson.name.email_confirm:
            user_list = [staffperson.name.pk]

    temp_list = []
    for student in student_list:
        if student.name.email and student.name.email_confirm:
            temp_list.append(student.name.pk)
    user_list.extend(temp_list)

    temp_list = []
    for group in group_list:
        user_in_group = group.users.all()
        for user in user_in_group:
            if user.email and user.email_confirm:
                temp_list.append(user.pk)
        user_list.extend(temp_list)

    user_list = set(user_list)
    user_list = list(user_list)
    return user_list


def get_list_unique_user_to_send_tg(staffperson, student_list, group_list) -> list:
    """ Отдает список уникальных пользователей, у которых есть Телеграм, и которые хотят получать сообщения на Телеграм """
    user_list = []
    if staffperson:
        if staffperson.name.tg_confirm:
            user_list = [staffperson.name.pk]

    temp_list = []
    for student in student_list:
        if student.name.tg_id and student.name.tg_confirm:
            temp_list.append(student.name.pk)
    user_list.extend(temp_list)

    temp_list = []
    for group in group_list:
        user_in_group = group.users.all()
        for user in user_in_group:
            if user.tg_id and user.tg_confirm:
                temp_list.append(user.pk)
        user_list.extend(temp_list)

    user_list = set(user_list)
    user_list = list(user_list)
    return user_list


def send_telegram(chat_id, message):
    """ Отправка сообщения в телеграм """
    configschool = ConfigSchool.objects.all()
    if configschool:
        configschool = configschool.first()
        BOT_TOKEN = configschool.telegram_bot_token
        BOT_TOKEN = BOT_TOKEN[:-ADMIXTURE_SIZE*2]
        params = {
            'text': message,
            'chat_id': chat_id
        }
        response = requests.get(f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage', params=params)
    return False


def send_phone(user_phone, message):
    """ Отправка сообщения по смс """
    configschool = ConfigSchool.objects.all()
    if configschool:
        print(user_phone, '-', message )

    return False


@shared_task
def send_email(email_list, message):
    """ Отправка сообщения на почту при регистрации. """
    backend, config = get_email_config()

    if config:
        try:
            server_response = send_mail(
                subject="",
                message=message,
                from_email=config.default_sender,
                recipient_list=email_list,
                connection=backend
            )
            return True
        except:
            return False


########################################################################


def create_period_lesson(self):
    """ Создание периодических уроков. """
    # TODO: Переделать этот УЖАС!!! Идея расширить модель Lesson (создан/не создан).
    # TODO: Добавить в функцию формирования таблицы расписания фильтрование по новому полю
    # TODO: И тогда не нужно дополнительно создавать дубликат урока, но добавить модель для сохранения связок уроков.

    ReportLesson.objects.all().delete()
    # Добавляем первый созданный в form_valid_е урок
    report_lesson = ReportLesson.objects.create(
        date_lesson=self.object.date_lesson,
        time_lesson=self.object.time_lesson,
        period=self.object.period,
        discipline=self.object.discipline,
        description=self.object.description,
        staffPerson=self.object.staffPerson,
        audience=self.object.audience,
        price=self.object.price,
        is_active=self.object.is_active,
        lesson=self.object,
    )
    students = self.object.student.all()
    groupstudents = self.object.groupstudents.all()
    report_lesson.student.set(students)
    report_lesson.groupstudents.set(groupstudents)

    configschool = ConfigSchool.objects.all().first()
    if configschool:

        lesson_start = self.object
        day_start = lesson_start.date_lesson
        period = lesson_start.period

        if period == CHOICES_PERIOD_LESSON['Каждый день']:
            time_delta = 1
            day_stop = day_start + timedelta(days=configschool.period_day)
            choice_range = configschool.period_day
        elif period == CHOICES_PERIOD_LESSON['Каждую неделю']:
            time_delta = 7
            day_stop = day_start + timedelta(days=configschool.period_week * time_delta)
            choice_range = configschool.period_week
        elif period == CHOICES_PERIOD_LESSON['Каждый месяц']:
            time_delta = 31
            day_stop = day_start + timedelta(days=configschool.period_month * time_delta)
            choice_range = configschool.period_month
        else:
            day_stop = day_start
            time_delta = 1
            choice_range = 1

        for i in range(choice_range - 1):
            if time_delta == 30.99:
                day_start = day_start + relativedelta(months=1)
            else:
                day_start = day_start + timedelta(days=time_delta)

            slot_control, message_mistake = validata_lesson_period(self, day_start)

            if slot_control:
                lesson = Lesson.objects.create(
                    date_lesson=day_start,
                    time_lesson=self.object.time_lesson,
                    period=self.object.period,
                    discipline=self.object.discipline,
                    description=self.object.description,
                    staffPerson=self.object.staffPerson,
                    audience=self.object.audience,
                    price=self.object.price,
                    is_active=self.object.is_active,
                )
                students = self.object.student.all()
                groupstudents = self.object.groupstudents.all()
                lesson.student.set(students)
                lesson.groupstudents.set(groupstudents)

                # Добавляем запись в таблицу Balance
                create_balance(lesson, students, groupstudents, self.object.staffPerson, self.object.price)

                report_lesson = ReportLesson.objects.create(
                    date_lesson=day_start,
                    time_lesson=self.object.time_lesson,
                    period=self.object.period,
                    discipline=self.object.discipline,
                    description=self.object.description,
                    staffPerson=self.object.staffPerson,
                    audience=self.object.audience,
                    price=self.object.price,
                    is_active=self.object.is_active,
                    lesson=lesson
                )
                students = self.object.student.all()
                groupstudents = self.object.groupstudents.all()
                report_lesson.student.set(students)
                report_lesson.groupstudents.set(groupstudents)
            else:
                date_time_slot = f'{day_start} {self.object.time_lesson}'
                time_slot = datetime.strptime(date_time_slot, '%Y-%m-%d %H:%M:%S').time()
                staffPerson = self.object.staffPerson.pk if self.object.staffPerson else ''
                audience = self.object.audience.pk if self.object.audience else ''
                students = self.object.student.all()
                groupstudents = self.object.groupstudents.all()
                report_lesson = ReportLesson.objects.create(
                    date_lesson=day_start,
                    time_lesson=self.object.time_lesson,
                    period=self.object.period,
                    discipline=self.object.discipline,
                    description=self.object.description,
                    staffPerson=self.object.staffPerson,
                    audience=self.object.audience,
                    price=self.object.price,
                    is_active=self.object.is_active,
                    report=message_mistake,
                    url_to_update=f'<a class="btn" href="/lesson/create/report/?{str(day_start)}?{str(time_slot)}?{str(self.object.discipline.pk)}?{str(self.object.description)}?{str(staffPerson)}?{str(audience)}?{None}?{None}?{str(self.object.price)}?{str(self.object.is_active)}">'
                )
                report_lesson.student.set(students)
                report_lesson.groupstudents.set(groupstudents)

        # email_list = []
        # report = ReportLesson.objects.all()
        # staff = report.first()
        # email_list.append(staff.staffPerson.name.email)
        # for lesson in report:
        #     students = lesson.student.all().values_list('name__email', flat=True)
        #     groups = lesson.groupstudents.all().values_list('users__email', flat=True)
        #     email_list.extend(students)
        #     email_list.extend(groups)
        # email_list = set(email_list)
        # email_list = list(email_list)

        report = ReportLesson.objects.filter(report='Создан')
        students = []
        groups = []
        staffPerson = report.first().staffPerson
        for lesson in report:
            stud = lesson.student.all()
            group = lesson.groupstudents.all()
            students.extend(stud)
            groups.extend(group)
        message_to_users(report, staffPerson, students, groups, 0)

    return True


def lesson_report_delete():
    """ Функция удаления созданных периодических уроков """
    report_list = ReportLesson.objects.filter(report='Создан')
    pk_list = [report.lesson.pk if report.lesson else None for report in report_list] # Проверяем, урок мог быть ранее удален
    delete_balance_period_lesson(pk_list)
    Lesson.objects.filter(pk__in=pk_list).delete()
    ReportLesson.objects.all().delete()
    return True



