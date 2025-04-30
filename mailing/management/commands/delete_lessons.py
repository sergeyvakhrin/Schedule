from calendar import c
from datetime import datetime

from django.core.management import BaseCommand
from django.db import connection

from balance.models import Balance, Subscription
from mailing.models import Lesson, CHOICES_TIME_LESSON, Discipline, Audience, StaffPerson, Student, GroupStudents


class Command(BaseCommand):

    def handle(self, *args, **options):

        Lesson.objects.all().delete()
        Balance.objects.all().delete()
        Subscription.objects.all().delete()

        with connection.cursor() as cursor:
                cursor.execute(f'TRUNCATE TABLE mailing_lesson RESTART IDENTITY CASCADE;')
        with connection.cursor() as cursor:
            cursor.execute(f'TRUNCATE TABLE balance_balance RESTART IDENTITY CASCADE;')
        with connection.cursor() as cursor:
            cursor.execute(f'TRUNCATE TABLE balance_subscription RESTART IDENTITY CASCADE;')
