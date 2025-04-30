from celery import shared_task
from django.core.mail import send_mail
import smtplib
from mailing.services import get_email_config




