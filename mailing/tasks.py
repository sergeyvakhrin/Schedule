import datetime
from datetime import timedelta

from celery import shared_task
from pprint import pprint
from smsaero import SmsAero, SmsAeroException

from config.settings import SMS_API_KEY, EMAIL_TO_SMSAERO
from mailing.models import Lesson
from mailing.services import get_list_unique_user_to_send_phone
from users.models import User

SMSAERO_EMAIL = SMS_API_KEY
SMSAERO_API_KEY = EMAIL_TO_SMSAERO


@shared_task
def sms_info_about_lesson_tomorrow():
    """ СМС информирование о назначенных ураках на завтра """
    print("Периодическая задача из Админки!!!!!!!!!!!!!!!")
    date_now = datetime.datetime.now().date()
    tomorrow = date_now + datetime.timedelta(days=1)

    lessons = Lesson.objects.filter(dete_lesson=tomorrow)

    for lesson in lessons:

        datetime_lesson_str = f'{lesson.date_lesson} {lesson.time_lesson}'
        datetime_lesson = datetime.strptime(datetime_lesson_str, '%Y-%m-%d %H:%M:%S')
        datetime_lesson = datetime_lesson.strftime("%d.%m.%Y %H:%M")
        staff = lesson.staffPerson if lesson.staffPerson else 'пока не назначен'

        student_list = lesson.student.all()
        group_list = lesson.groupstudents.all()
        staffperson = lesson.staffPerson

        user_id_list_phone = get_list_unique_user_to_send_phone(staffperson, student_list, group_list)
        users_phone = User.objects.filter(pk__in=user_id_list_phone)

        message = f'На завтра назначен урок по дисциплине {lesson.discipline} на {datetime_lesson}. Преподаватель {staff}. Стоимость посещения {lesson.price} руб.\n\n'

        for user in users_phone:
            phone = user.phone # TODO: привести к int
            send_sms(phone, message)

    return True




def send_sms(phone: int, message: str) -> dict:
    """
    Sends an SMS message

    Parameters:
    phone (int): The phone number to which the SMS message will be sent.
    message (str): The content of the SMS message to be sent.

    Returns:
    dict: A dictionary containing the response from the SmsAero API.
    """
    api = SmsAero(SMSAERO_EMAIL, SMSAERO_API_KEY)
    return api.send_sms(phone, message)