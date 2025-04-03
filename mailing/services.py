from calendar import Calendar
from datetime import datetime, timedelta
import smtplib
from datetime import timedelta

import os
import smtplib
from email.header import Header
from email.mime.text import MIMEText

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from django.contrib.messages.context_processors import messages
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404

from balance.models import Balance
from balance.services import create_balance
from config.settings import EMAIL_HOST_USER

from mailing.models import DateSchedule, Lesson, StaffPerson, Audience, Student, GroupStudents, Discipline, \
    CHOICES_TIME_LESSON, CHOICES_PERIOD_LESSON, ReportLesson

from users.models import User


def clean_lessonform_create(self, date_control=False):
    """ Подготовка данных на валидацию при создании одного урока для выдачи ошибки в форму """
    if not date_control:
        date_control = self.cleaned_data['date_lesson']
    time_control = self.cleaned_data['time_lesson']
    audience_control = self.cleaned_data['audience']
    staffPerson = self.cleaned_data['staffPerson']
    student_list = self.cleaned_data['student']
    group_list = self.cleaned_data['groupstudents']
    control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list)
    return control_ok, message_mistake


# def clean_reportlessonform(self, date_control=False):
#     """ Подготовка данных на валидацию при обновлении одного урока из репорта для выдачи ошибки в форму """
#     lesson = self.instance.lesson
#     if not date_control:
#         date_control = lesson.date_lesson if lesson else self.cleaned_data['date_lesson']
#     time_control = lesson.time_lesson if lesson else self.cleaned_data['time_lesson']
#     audience_control = lesson.audience if lesson else self.cleaned_data['audience']
#     staffPerson = lesson.staffPerson if lesson else self.cleaned_data['staffPerson']
#     student_list = lesson.student.all() if lesson else self.cleaned_data['student']
#     group_list_in_cleaned_data = lesson.groupstudents.all() if lesson else self.cleaned_data['groupstudents']
#     control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list_in_cleaned_data)
#     return control_ok, message_mistake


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

    if audience_count <= lesson_count:
        return False, f"{date_control} {time_control}: В это время все аудитории заняты! Выберите другое время."
    elif lesson_list.filter(date_lesson=date_control, time_lesson=time_control, audience=audience_control).exists() and audience_control:
        return False, f"{date_control} {time_control}: Аудитория {audience_control.name} в это время занята! Выберите другую аудиторию или другое время."

    if lesson_list.filter(date_lesson=date_control, time_lesson=time_control, staffPerson=staffPerson).exists() and staffPerson:
        return False, f"{date_control} {time_control}: Преподаватель {staffPerson.name} в это время занят! Выберите другого преподавателя или другое время."

    for student in student_list:
        for group in group_list:
            students_in_group_list = group.users.values_list('id', flat=True)
            if student.name.pk in list(students_in_group_list):
                return False, f"Ученик {student.name} в составе группы, которую поставили в этот урок! Уберите ученика из урока, так как он уже будет с группой на создаваемом уроке."
        if lesson_list.filter(date_lesson=date_control, time_lesson=time_control, student=student).exists():
            return False, f"{date_control} {time_control}: Ученик {student.name} в это время уже учится! Выберите другое время."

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


def get_month_year(date_form):
    """ Получаем месяц и год для расписания """
    if date_form and date_form != 'Время':
        date_form = date_form.replace(' ', '')
        date_form = date_form.replace('.', '')
        date_now = datetime.strptime(date_form, '%d%m%Y')
    else:
        date_now = datetime.now()
    day_date = date_now.day
    month = date_now.month
    year = date_now.year
    return day_date, month, year


def get_head_get_context_data(self, context, object_content):
    """ Получаем вводные данные для get_context_data(self, *, object_list=None, **kwargs) """
    date_form = self.request.GET.get('datepicker')
    _, month, year = get_month_year(date_form)
    context['head_table'] = ['Время']
    context['time_slot'] = []
    context['head_content'] = object_content
    c = Calendar()
    for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
        context['head_table'].append(day_month.strftime('%d.%m.%Y'))
    return context, month, year


def get_content_if(context, month, year, queryset_db, btn_add=False):
    """ Формируем строки таблицы по временнЫм слотам. """
    # TODO: Добавить автоматическую подстановку преподавателя (аудитории, ученика, группы в зависимости от типа расписания) в форму создания
    count_audience = Audience.objects.filter().count()
    c = Calendar()
    for time_slots in CHOICES_TIME_LESSON:
        time_slot = time_slots[1]
        if time_slot == '------':
            continue
        temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
        for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
            lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot)
            if lesson_in_date_timeslot:
                # lesson_in_date_timeslot = queryset_db.filter(date_lesson=day_month, time_lesson=time_slot)
                lessons_list_name = []
                for lesson in lesson_in_date_timeslot:
                    color = lesson.audience.color if lesson.audience else 'dark'
                    slot = f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-{color}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}</a>'
                    lessons_list_name.append(slot)
                if btn_add:
                    lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
                    if count_audience > lesson_list_slot:
                        discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None,None,None,None,None,None,None
                        lessons_list_name.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Добавить</a>')
                temp_list.append('\n'.join(lessons_list_name))
            else:
                lesson_list_slot = Lesson.objects.filter(date_lesson=day_month, time_lesson=time_slot).count()
                if count_audience <= lesson_list_slot:
                    temp_list.append(f'<a style="height:;width:80px" type="submit" class="btn btn-sm btn-outline-secondary" disabled>Каб.занят</a>')
                else:
                    discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None,None,None,None,None,None,None
                    temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
        context['time_slot'].append(temp_list)
    return context


def get_content_else(context, month, year):
    """ Формируем пустое расписание """
    c = Calendar()
    for time_slot in CHOICES_TIME_LESSON:
        time_slot = time_slot[1]
        if time_slot == '------':
            continue
        temp_list = [f'<p class="text-info text-center">{time_slot}</p>']
        for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
            discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None,None,None,None,None,None,None
            temp_list.append(
                f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_month}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>'
            )
        context['time_slot'].append(temp_list)
    return context


def get_date_time_for_form_create(date_time_slot):
    """ Получаем дату и время из переданных параметров из html для создания урока """
    date_slot, time_slot, discipline, description, staffPerson, audience, student, groupstudents, price, is_active = date_time_slot.split('?')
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
    from .models import EmailConfig
    config = EmailConfig.objects.first()
    if not config:
        raise ValueError("Не заданы настройки почтового сервера")
    backend = EmailBackend(
        host=config.smtp_server,
        port=config.port,
        username=config.username,
        password=config.password,
        use_tls=config.use_tls,
        use_ssl=config.use_ssl,
        fail_silently=False
    )
    return backend, config


def send_mail_userregisterform(cleaned_data):
    """ Отправка сообщения на почту при регистрации. """
    backend, config = get_email_config()

    try:# TODO: ВКЛЮЧИТЬ В БОЕВОМ РЕЖИМЕ!!!!
        server_response = send_mail(
            subject="Регистрация в он-лайн сервисе школы вокала.",
            message=f"Поздравляем!\nВы зарегистрировались в он-лайн сервисе школы вокала!\n"
                    f"Теперь Вы можете пользоваться он-лайн расписанием и планировать свое время.\n"
                    f"Не забудьте в личном кабинете заполнить номер телефона и телеграм ник, для получения "
                    f"информации об обновлениях в расписании и новостях школы.",
            from_email=config.default_sender,
            recipient_list=[cleaned_data],
            connection=backend
        )
        return cleaned_data
    except smtplib.SMTPException as server_response:
        return


def send_mail_registerview(token, email):
    """ Отправка письма при регистрации. """
    backend, config = get_email_config()

    # host = self.request.get_host() # TODO: включить на рабочем сервере
    host = 'localhost.parlamentsv.netcraze.link'
    url = f'http://{host}/users/email-confirm/{token}/'
    try:
        send_mail(
            subject="Подтверждение почты",
            message=f"Перейти по ссылке для подтвеждения почты: {url}",
            from_email=config.default_sender,
            recipient_list=[email],
            connection = backend
        )
        return True
    except smtplib.SMTPException as server_response:
        return


def send_mail_recovery_password(token, email):
    """ Отправка письма при восстановлении пароля. """
    backend, config = get_email_config()

    send_mail(
        subject="Смена пароля",
        message=f"Автоматически сформированный пароль: {token}",
        from_email=config.default_sender,
        recipient_list=[email],
        connection=backend
    )

#
# def send_mail_createview(token, email):
#     """ Отправка письма при создании пользователя. """
#     # host = self.request.get_host() # TODO: включить на рабочем сервере
#     host = 'localhost.parlamentsv.netcraze.link'
#     url = f'http://{host}/users/email-confirm/{token}/'
#     server_response = send_mail(
#         subject="Регистрация в он-лайн сервисе школы вокала.",
#         message=f"Поздравляем!\nВы зарегистрировались в он-лайн сервисе школы вокала!\n"
#                 f"Теперь Вы можете пользоваться он-лайн расписанием и планировать свое время.\n"
#                 f"Не забудьте в личном кабинете заполнить номер телефона и телеграм ник, для получения "
#                 f"информации об обновлениях в расписании и новостях школы.\n\n"
#                 f"Перейти по ссылке для подтвеждения почты: {url}",
#         from_email=EMAIL_HOST_USER,
#         recipient_list=[email]
#     )
#     return server_response





########### ШТЭВМАН ВЛАДИМИР #############################

from django.core.mail import EmailMultiAlternatives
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


#########################################################################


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

    lesson_start = self.object
    day_start = lesson_start.date_lesson
    period = lesson_start.period

    if period == CHOICES_PERIOD_LESSON['Каждый день']:
        day_stop = day_start + timedelta(days=29)
        time_delta = 1
    elif period == CHOICES_PERIOD_LESSON['Каждую неделю']:
        day_stop = day_start + timedelta(days=89)
        time_delta = 7
    elif period == CHOICES_PERIOD_LESSON['Каждый месяц']:
        day_stop = day_start + timedelta(days=394)
        time_delta = 30.41
    else:
        day_stop = day_start
        time_delta = 1

    while day_start <= day_stop:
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

    return 0


def lesson_report_delete():
    """ Функция удаления созданных периодических уроков """
    report_list = ReportLesson.objects.filter(report='Создан')
    pk_list = [report.lesson.pk for report in report_list]
    Lesson.objects.filter(pk__in=pk_list).delete()
    Balance.objects.filter(lesson__pk__in=pk_list).delete()
    return ReportLesson.objects.all().delete()




#################### СТАРОЕ ################################



# def create_slots():
#     """
#     Применяется для создания сетки Слотов расписания на год вперед.
#     Создаются объекты и далее передаются в форму для заполнения расписания
#     Для очистки пустых Слотов: DateSchedule.objects.filter(lesson_list=None).delete()
#     """
#     date_now = datetime.now()
#     new_schedule = []
#
#     schedule_exists = DateSchedule.objects.all().exists()
#     if schedule_exists:
#         schedule = DateSchedule.objects.all()
#
#     lessons_exists = Lesson.objects.all().exists()
#     if lessons_exists:
#         lessons = Lesson.objects.all()
#
#     if schedule_exists:
#         print("В базе есть слоты расписания")
#         last_schedule = schedule.order_by('-date_schedule', '-time_schedule')
#         last_date_schedule = last_schedule[0].date_schedule
#         last_time_schedule = last_schedule[0].time_schedule
#         date_str = f'{last_date_schedule} {last_time_schedule}'
#         last_datetime_schedule = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
#
#         start_datetime = last_datetime_schedule
#         finish_datetime = date_now + timedelta(days=365)
#         print(start_datetime, '/', finish_datetime)
#         while start_datetime <= finish_datetime:
#             print(start_datetime)
#             slot_date = start_datetime.date()
#             slot_time = start_datetime.time()
#             slot_schedule = schedule.filter(date_schedule=slot_date).filter(time_schedule=slot_time).exists()
#
#             if not slot_schedule:
#
#                 if lessons_exists and lessons.filter(date_lesson=slot_date, time_lesson=slot_time):
#                     print("В базе со слотами есть уроки 1")
#                     print("Добавляем уроки в создаваемые слоты 1")
#                     # Получаю список уроков на конкретный день и время
#                     lesson_list = lessons.filter(date_lesson=slot_date, time_lesson=slot_time)
#                     # Создаю новый слот в расписании
#                     new_slot_schedule = DateSchedule.objects.create(date_schedule=slot_date, time_schedule=slot_time)
#                     # Добавляю в новый слот полученные уроки
#                     new_slot_schedule.lesson_list.set(lesson_list)
#                 else:
#                     new_schedule.append(DateSchedule(date_schedule=slot_date, time_schedule=slot_time))
#             else:
#                 if lessons_exists and lessons.filter(date_lesson=slot_date, time_lesson=slot_time):
#                     print("В базе со слотами есть уроки 2")
#                     print("Добавляем уроки в создаваемые слоты 2")
#                     DateSchedule.objects.filter(date_schedule=slot_date, time_schedule=slot_time).delete()
#                     # Получаю список уроков на конкретный день и время
#                     lesson_list = lessons.filter(date_lesson=slot_date, time_lesson=slot_time)
#                     # Получаем текущий слот в расписании
#                     new_slot_schedule = DateSchedule.objects.create(date_schedule=slot_date, time_schedule=slot_time)
#                     # Добавляю в новый слот полученные уроки
#                     new_slot_schedule.lesson_list.set(lesson_list)
#
#             start_datetime = start_datetime + timedelta(hours=1)
#
#             if_date = start_datetime.date()
#             if_time = start_datetime.time()
#             if str(if_time) == '21:00:00':
#                 start_datetime = f'{if_date} 08:00'
#                 start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
#                 start_datetime = start_datetime + timedelta(days=1)
#
#         DateSchedule.objects.bulk_create(new_schedule)
#
#     else:
#         print("В базе НЕТ слотов расписания")
#         print(f"Создание слотов на текущий {date_now.year} год...")
#         date_year = date_now.year
#         start_datetime = f'{date_year}-01-01 08:00'
#         start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
#         finish_datetime = f'{date_year}-12-31 20:00'
#         finish_datetime = datetime.strptime(finish_datetime, '%Y-%m-%d %H:%M')
#         print(start_datetime, '/', finish_datetime)
#
#         while start_datetime <= finish_datetime:
#             slot_date = start_datetime.date()
#             slot_time = start_datetime.time()
#
#             if lessons_exists and lessons.filter(date_lesson=slot_date, time_lesson=slot_time):
#                 print("В базе со слотами есть уроки 1")
#                 print("Добавляем уроки в создаваемые слоты 1")
#                 # Получаю список уроков на конкретный день и время
#                 lesson_list = lessons.filter(date_lesson=slot_date, time_lesson=slot_time)
#                 # Создаю новый слот в расписании
#                 new_slot_schedule = DateSchedule.objects.create(date_schedule=slot_date, time_schedule=slot_time)
#                 # Добавляю в новый слот полученные уроки
#                 new_slot_schedule.lesson_list.set(lesson_list)
#             else:
#                 new_schedule.append(DateSchedule(date_schedule=slot_date, time_schedule=slot_time))
#
#             start_datetime = start_datetime + timedelta(hours=1)
#
#             if_date = start_datetime.date()
#             if_time = start_datetime.time()
#             if str(if_time) == '21:00:00':
#                 start_datetime = f'{if_date} 08:00'
#                 start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
#                 start_datetime = start_datetime + timedelta(days=1)
#
#         DateSchedule.objects.bulk_create(new_schedule)
#
#
# def change_slot(lesson, new_lesson_date, new_lesson_time, old_lesson_date, old_lesson_time):
#     """ При изменении даты или времени Урока, меняется старый слот и новый слот расписания """
#
#     print('OLD:', old_lesson_date, '/', old_lesson_time)
#     print('NEW:', new_lesson_date, '/', new_lesson_time)
#
#     old_slot_schedule = DateSchedule.objects.filter(date_schedule=old_lesson_date, time_schedule=old_lesson_time).exists()
#     if old_slot_schedule:
#         # Слот существует - меняем lesson_list
#         old_slot = DateSchedule.objects.filter(date_schedule=old_lesson_date, time_schedule=old_lesson_time)
#         print(old_slot[0].pk)
#         if len(old_slot) == 1:
#             old_lesson_list = old_slot[0].lesson_list
#             print(type(old_lesson_list))
#             print(old_lesson_list)
#
#         else:
#             print("Необходимо реализовать метод удаления ДУБЛИКАТОВ!!! слотов расписания!!!")
#     else:
#         print("Слот не существует - ни чего не делаем, слот создастся при обращении к расписанию create_slots()")
#         lesson_list = Lesson.objects.filter(pk=lesson.pk)
#         new_slot = DateSchedule.objects.create(date_schedule=new_lesson_date, time_schedule=new_lesson_time)
#         new_slot.lesson_list.set(lesson_list)


    # new_slot_schedule = DateSchedule.objects.filter(date_schedule=new_lesson_date, time_schedule=new_lesson_time).exists()
    # if new_slot_schedule:
    #     old_slot = DateSchedule.objects.filter(date_schedule=new_lesson_date, time_schedule=new_lesson_time)




# def start():
#     """ Функция для реализации периодических задач """
#     scheduler = BackgroundScheduler()
#     scheduler.add_job(get_mailings, 'interval', seconds=10)
#     scheduler.start()


# def get_mailings():
#     """ Функция для получения стека рассылок """
#
#     # Словарь, где ключ Объект Рассылка, а значение список Объектов Клиентов - стек для send_mail()
#     mailing_client_dict: dict = {}
#     date_time = datetime.datetime.now(pytz.utc) # Todo: установить местное время
#     print("Получаем текущую даты и время:", date_time)
#
#     # Получили список объектов рассылок")
#     mailing_list = Mailing.objects.all()
#
#     for mailing in mailing_list:
#         # Получаем дату последней успешной попытки рассылки
#         attempt_date_mailing = Attempt.objects.filter(mailing_id_id=mailing.id).exclude(status="False").order_by(
#             'date_last_attempt').last()
#         # Проверяем активность рассылки -", mailing.status)
#         if mailing.status == 'W' and mailing.is_published:
#             # Проверяем наличие успешных попыток -", attempt_list_mailing)
#             if attempt_date_mailing is None:
#                 # Проверяем дату первой отправки с текущей датой", mailing.date_of_first_dispatch, date_time)
#                 if mailing.date_of_first_dispatch <= date_time:
#                     mailing_client_dict[mailing] = mailing.client_list.all()
#             else:
#                 # Сверяем дату последней удачной попытки с периодичностью рассылки
#                 if mailing.periodicity == "D":
#                     periodicity_date = attempt_date_mailing.date_last_attempt + datetime.timedelta(days=1) # Todo: убрать в одельную функцию
#                     if periodicity_date <= date_time:
#                         # Todo: В periodicity_date добавить присвоение времени из рассылки
#                         mailing_client_dict[mailing] = mailing.client_list.all()
#                 elif mailing.periodicity == "W":
#                     periodicity_date = attempt_date_mailing.date_last_attempt + datetime.timedelta(days=7) # Todo: убрать в одельную функцию
#                     if periodicity_date <= date_time:
#                         # Todo: В periodicity_date добавить присвоение времени из рассылки
#                         mailing_client_dict[mailing] = mailing.client_list.all()
#                 elif mailing.periodicity == "M":
#                     periodicity_date = attempt_date_mailing.date_last_attempt + datetime.timedelta(days=30) # Todo: убрать в одельную функцию
#                     if periodicity_date <= date_time:
#                         # Todo: В periodicity_date добавить присвоение времени из рассылки
#                         mailing_client_dict[mailing] = mailing.client_list.all()
#     # Передаем полученные данные на отправку
#     do_send_mail(mailing_client_dict)
#
#
# def do_send_mail(mailing_client_dict):
#     """ Футкция для рассылки """
#     print("Колличество рассылок:", len(mailing_client_dict))
#     count = 0
#     for mailing, client_list in mailing_client_dict.items():
#         count += 1
#         print(count)
#         clients = [client.email for client in client_list]
#         try:
#             print(f'Рассылка: {mailing.message_id.title}\n'
#                   f'Сообщение: {mailing.message_id.message}\n'
#                   f'Получатели: {clients}')
#
#             print("РАССЫЛКА ОТКЛЮЧЕНА!!!")
#             # server_response = send_mail(
#             #     subject=mailing.message_id.title,
#             #     message=mailing.message_id.message,
#             #     from_email=EMAIL_HOST_USER,
#             #     recipient_list=clients,
#             #     fail_silently=False,
#             # )
#             # Attempt.objects.create(status=True, server_response=server_response, mailing_id=Mailing.objects.get(pk=mailing.id), owner=mailing.owner)
#         except smtplib.SMTPException as server_response:
#             print("РАССЫЛКА ОТКЛЮЧЕНА!!!")
#             # Attempt.objects.create(status=False, server_response=server_response, mailing_id=Mailing.objects.get(pk=mailing.id), owner=mailing.owner)


