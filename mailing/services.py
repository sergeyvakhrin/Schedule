from datetime import datetime
import smtplib
from datetime import timedelta

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from django.core.mail import send_mail

from config.settings import EMAIL_HOST_USER
from mailing.models import DateSchedule
from tttt import finish_datetime
from users.models import User


def verification_slots_schedule():
    """
    Проверяем пропущенные слоты в расписании.
    Ищем уроки, которые должны быть в этом слоте. TODO: НЕ СДАЛАН ПОИСК
    Создаем потерянный слот.
    """
    date_now = datetime.now()
    date_now_date = date_now.date()
    date_now_time = date_now.time()
    print(date_now)
    new_schedule = []

    if DateSchedule.objects.all().exists():
        print("В базе есть слоты расписания")

        first_schedule = DateSchedule.objects.order_by('date_schedule', 'time_schedule')
        first_date_schedule = first_schedule[0].date_schedule
        first_time_schedule = first_schedule[0].time_schedule
        date_str = f'{first_date_schedule} {first_time_schedule}'
        first_datetime_schedule = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')

        last_schedule = DateSchedule.objects.order_by('-date_schedule', '-time_schedule')
        last_date_schedule = last_schedule[0].date_schedule
        last_time_schedule = last_schedule[0].time_schedule
        date_str = f'{last_date_schedule} {last_time_schedule}'
        last_datetime_schedule = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')

        print(first_datetime_schedule, '/', last_datetime_schedule)

        first_year = first_datetime_schedule.year
        start_datetime = f'{first_year}-01-01 08:00'
        start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
        last_year = last_datetime_schedule.year
        finish_datetime = f'{last_year}-12-31 20:00'
        finish_datetime = datetime.strptime(finish_datetime, '%Y-%m-%d %H:%M')

        schedule_v2 = DateSchedule.objects.all()

        while start_datetime < finish_datetime:
            start_date = start_datetime.date()
            start_time = start_datetime.time()
            cell_schedule = schedule_v2.filter(date_schedule=start_date).filter(time_schedule=start_time).exists()
            if not cell_schedule:
                # TODO: Добавить поиск Уроков, которые должны быть в этом слоте. И создать слот с уроками!!!!!
                new_schedule.append(DateSchedule(date_schedule=start_date, time_schedule=start_time))
            start_datetime = start_datetime + timedelta(hours=1)

            if_date = start_datetime.date()
            if_time = start_datetime.time()
            if str(if_time) == '21:00:00':
                start_datetime = f'{if_date} 08:00'
                start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
                start_datetime = start_datetime + timedelta(days=1)

        DateSchedule.objects.bulk_create(new_schedule)


def create_general_schedule():
    """
    Применяется для создания сетки Слотов расписания на год вперед.
    Создаются объекты и далее передаются в форму для заполнения расписания
    Для очистки пустых Слотов: DateSchedule.objects.filter(lesson_list=None).delete()
    """
    date_now = datetime.now()
    date_now_date = date_now.date()
    date_now_time = date_now.time()
    print(date_now)
    new_schedule = []

    if DateSchedule.objects.all().exists():
        print("В базе есть слоты расписания")


        #
        # if last_datetime_schedule  < date_now + timedelta(days=365):
        #     print(11111111111111, last_datetime_schedule, '<', timedelta(days=365) + date_now)
        #
        #
        #
        #     schedule_v2 = DateSchedule.objects.all()
        #     # for item in schedule_v2:
        #     #     print(item.date_schedule, item.time_schedule)
        #
        #
        #     start_datetime = datetime.strptime('2025-03-01 8:00', '%Y-%m-%d %H:%M')
        #     # if last_datetime_schedule - date_now < timedelta(days=100):
        #     #     finish_datetime = last_datetime_schedule + timedelta(days=365)
        #     # else:
        #     #     finish_datetime = last_datetime_schedule + timedelta(days=1)
        #     finish_datetime = date_now + timedelta(days=365)
        #
        #     while start_datetime < finish_datetime:
        #         start_date = start_datetime.date()
        #         start_time = start_datetime.time()
        #         cell_schedule = schedule_v2.filter(date_schedule=start_date).filter(time_schedule=start_time).exists()
        #         if not cell_schedule:
        #             # print(start_date, '/', start_time)
        #             # print(schedule_v2.filter(date_schedule=start_date).filter(time_schedule=start_time))
        #             new_schedule.append(DateSchedule(date_schedule=start_date, time_schedule=start_time))
        #         start_datetime = start_datetime + timedelta(hours=1)
        #
        #         if_date = start_datetime.date()
        #         if_time = start_datetime.time()
        #         if str(if_time) == '21:00:00':
        #             start_datetime = f'{if_date} 08:00'
        #             start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
        #             start_datetime = start_datetime + timedelta(days=1)
        #
        #     DateSchedule.objects.bulk_create(new_schedule)
        # else:
        #     print(222222222222222222, last_datetime_schedule, '>=', timedelta(days=365) + date_now)

    else:
        print("В базе НЕТ слотов расписания")
        date_year = date_now.year
        start_datetime = f'{date_year}-01-01 08:00'
        start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
        finish_datetime = f'{date_year}-12-31 20:00'
        finish_datetime = datetime.strptime(finish_datetime, '%Y-%m-%d %H:%M')
        print(start_datetime, '/', finish_datetime)

        while start_datetime <= finish_datetime:
            start_date = start_datetime.date()
            start_time = start_datetime.time()
            new_schedule.append(DateSchedule(date_schedule=start_date, time_schedule=start_time))
            start_datetime = start_datetime + timedelta(hours=1)

            if_date = start_datetime.date()
            if_time = start_datetime.time()
            if str(if_time) == '21:00:00':
                start_datetime = f'{if_date} 08:00'
                start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
                start_datetime = start_datetime + timedelta(days=1)

        DateSchedule.objects.bulk_create(new_schedule)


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


