from datetime import datetime, timedelta
import requests
import json

from celery import shared_task

from balance.models import ConfigSchool
from mailing.models import Lesson
from mailing.services import get_list_unique_user_to_send_phone
from users.models import User


@shared_task
def set_schedule(*args, **kwargs):
    """ Периодическая задача """
    print("set_schedule")
    date_now = datetime.now().date()
    time_now = datetime.now().time()

    configschool = ConfigSchool.objects.first()
    if configschool:
        last_send_sms = configschool.last_send_sms
        time_sms = configschool.time_sms
        if last_send_sms is None and time_now > time_sms:
            sms_info_about_lesson_tomorrow()
            return True
        date_last_send_sms = last_send_sms.date()
        if date_last_send_sms == date_now:
            return True
        if time_now > time_sms:
            sms_info_about_lesson_tomorrow()
            return True
    return False


def sms_info_about_lesson_tomorrow():
    """ СМС информирование о назначенных ураках на завтра """
    print("sms_info_about_lesson_tomorrow")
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

            text = f'{name} {message}'

            print(phone, text)

            configschool = ConfigSchool.objects.first()
            if configschool:
                configschool.last_send_sms = datetime.now()
                configschool.save()
                email_smsaero = configschool.email_smsaero
                smsaero_api_key = configschool.smsaero_api_key[:32]
                send_url = f'https://{email_smsaero}:{smsaero_api_key}@gate.smsaero.ru/v2/sms/send?number={phone}&text={text}&sign=SMSAero'

                response = requests.request("GET", send_url)
                response = json.loads(response.text)

                print(response)
    return True
