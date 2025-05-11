from datetime import datetime, timedelta
import requests
import json

from celery import shared_task

from config.settings import SMS_API_KEY, EMAIL_TO_SMSAERO
from mailing.models import Lesson
from mailing.services import get_list_unique_user_to_send_phone
from users.models import User


SMSAERO_EMAIL = EMAIL_TO_SMSAERO
SMSAERO_API_KEY = SMS_API_KEY


@shared_task
def sms_info_about_lesson_tomorrow():
    """ СМС информирование о назначенных ураках на завтра """
    date_now = datetime.now().date()
    tomorrow = date_now + timedelta(days=1)

    lessons = Lesson.objects.filter(date_lesson=tomorrow)

    for lesson in lessons:

        student_list = lesson.student.all()
        group_list = lesson.groupstudents.all()
        staffperson = lesson.staffPerson

        user_id_list_phone = get_list_unique_user_to_send_phone(staffperson, student_list, group_list)
        users_phone = User.objects.filter(pk__in=user_id_list_phone)

        message = f', завтра урок по дисциплине {lesson.discipline} в {lesson.time_lesson}.'

        allowed_characters = '+-() 0123456789'
        delete_characters = '+-() '
        for user in users_phone:
            name = user.first_name
            phone = user.phone
            for item in phone:
                if item not in allowed_characters:
                    phone = phone.replace(item, '')
                if item in delete_characters:
                    phone = phone.replace(item, '')

            text = f'{name}+{message}'

            send_url = f'https://{SMSAERO_EMAIL}:{SMSAERO_API_KEY}@gate.smsaero.ru/v2/sms/send?number={phone}&text={text}&sign=SMSAero'

            response = requests.request("GET", send_url)
            response = json.loads(response.text)

            print(response)
