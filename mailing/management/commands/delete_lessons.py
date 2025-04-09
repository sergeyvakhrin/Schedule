from calendar import c
from datetime import datetime

from django.core.management import BaseCommand

from mailing.models import Lesson, CHOICES_TIME_LESSON, Discipline, Audience, StaffPerson, Student, GroupStudents


class Command(BaseCommand):

    def handle(self, *args, **options):

        Lesson.objects.all().delete()
