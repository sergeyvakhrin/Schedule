from django.core.mail import send_mail

from mailing.services import get_email_config

import smtplib
from celery import shared_task


@shared_task
def send_mail_registerview(token, email, host):
    """ Отправка письма при регистрации. """
    backend, config = get_email_config()

    if config:
        url = f'http://{host}/users/email-confirm/{token}/'
        try:
            server_response = send_mail(
                subject="Подтверждение почты",
                message=f"Перейти по ссылке для подтвеждения почты: {url}",
                from_email=config.default_sender,
                recipient_list=[email],
                connection = backend
            )
            return True
        except:
            return False


@shared_task
def send_mail_userregisterform(cleaned_data):
    """ Отправка сообщения на почту при регистрации. """
    backend, config = get_email_config()

    if config:
        try:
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
        except:
            return False


@shared_task
def send_mail_recovery_password(token, email):
    """ Отправка письма при восстановлении пароля. """
    backend, config = get_email_config()

    if config:
        send_mail(
            subject="Смена пароля",
            message=f"Автоматически сформированный пароль: {token}",
            from_email=config.default_sender,
            recipient_list=[email],
            connection=backend
        )
        return True
    return False
