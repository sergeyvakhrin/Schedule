from calendar import c
from datetime import datetime

from django.core.management import BaseCommand

from mailing.models import Lesson, CHOICES_TIME_LESSON, Discipline, Audience, StaffPerson, Student, GroupStudents


class Command(BaseCommand):

    def handle(self, *args, **options):

        Lesson.objects.all().delete()
        audience = Audience.objects.all()
        staff = StaffPerson.objects.all()
        discipline = Discipline.objects.all()
        student = Student.objects.all()
        group = GroupStudents.objects.all()

        date_time = datetime.now()
        year = date_time.year
        month = date_time.month

        q = min([audience.count(), staff.count(), discipline.count(), student.count()])

        count = 0
        for aud in audience:
            for time_slots in CHOICES_TIME_LESSON:
                time_slot = time_slots[1]
                if time_slot == '------':
                    continue
                for day_month in [x for x in c.itermonthdates(year, month) if x.month == month]:
                    lesson = Lesson.objects.create(date_lesson=day_month, time_lesson=time_slot, discipline=discipline[count], audience=aud, staffPerson=staff[count])
                    lesson.student.set(student)
                    lesson.groupstudents.set(group)
            count += 1
