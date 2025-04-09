from datetime import datetime

from mailing.services import get_list_unique_user_to_send_tg, get_list_unique_user_to_send_email, send_telegram, \
    send_email
from users.models import User
from celery import shared_task


@shared_task
def message_ot_users(lesson, staffperson, student_list, group_list):
    """ Отправка сообщений в Телеграм """
    user_id_list_tg = get_list_unique_user_to_send_tg(staffperson, student_list, group_list)
    user_id_list_email = get_list_unique_user_to_send_email(staffperson, student_list, group_list)
    users_tg = User.objects.filter(pk__in=user_id_list_tg)
    users_email = User.objects.filter(pk__in=user_id_list_email)

    datetime_lesson_str = f'{lesson.date_lesson} {lesson.time_lesson}'
    datetime_lesson = datetime.strptime(datetime_lesson_str, '%Y-%m-%d %H:%M:%S')
    datetime_lesson = datetime_lesson.strftime("%d.%m.%Y %H:%M")
    staff = lesson.staffPerson if lesson.staffPerson else 'пока не назначен'

    message = f'Вам назначен урок по дисциплине {lesson.discipline} на {datetime_lesson}. Преподаватель {staff}. Стоимость посещения {lesson.price} руб.'
    for user in users_tg:
        send_telegram(user.tg_id, message)
    email_list = []
    for user in users_email:
        email_list.append(user.email)
    send_email(email_list, message)
    return True
