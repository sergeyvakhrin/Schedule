import os
import smtplib
from email.header import Header
from email.mime.text import MIMEText


# from mailing.models import Organization
#
#
# def get_email_settings():
#     EMAIL_ = Organization.objects.all()[0]
#
#     return {
#         'EMAIL_HOST_Organization': EMAIL_.EMAIL_HOST_Organization,
#         'EMAIL_PORT_Organization': EMAIL_.EMAIL_PORT_Organization,
#         'EMAIL_HOST_USER_Organization': EMAIL_.EMAIL_HOST_USER_Organization,
#         'EMAIL_HOST_PASSWORD_Organization': EMAIL_.EMAIL_HOST_PASSWORD_Organization,
#         'EMAIL_USE_SSL_Organization': EMAIL_.EMAIL_USE_SSL_Organization
#     }




# EMAIL_HOST=smtp.yandex.ru
# EMAIL_PORT=465
# EMAIL_HOST_USER=sergvahrin@yandex.ru
# EMAIL_HOST_PASSWORD=vgaanjotajqalhia
# EMAIL_USE_SSL=True


################# ДАНИЛ #######################

# def sendmail_cmd(recipients_emails: list, title: str, content: str):
#     """
#     Функция отправки писем
#     """
#     smtp_server = "smtp.yandex.ru"
#
#     login = os.environ.get("EMAIL_USER")
#     password = os.environ.get("EMAIL_PASSWORD")
#
#     msg = MIMEText(content, "plain", "utf-8")
#     msg["Subject"] = Header(title, "utf-8")
#     msg["From"] = login
#     msg["To"] = ", ".join(recipients_emails)
#
#     s = smtplib.SMTP(smtp_server, 587, timeout=10)
#     s.set_debuglevel(1)
#     try:
#         s.starttls()
#         s.login(login, password)
#         s.sendmail(msg["From"], recipients_emails, msg.as_string())
#     finally:
#         # print(msg)
#         s.quit()

######################################################






