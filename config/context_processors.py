from django.contrib.auth.models import AnonymousUser

from balance.models import OpenShift
from mailing.models import StaffPerson, Audience, Student, GroupStudents, Discipline


def schedule_menu(request):
    """ Передаем в весь проект меню расписания (через settings.py TEMPLATES context_processors) """
    # TODO: Добавить низкоуровневое кеширование меню, для сокращения обращения к базе

    auth_user = request.user

    shifts = OpenShift.objects.all().order_by('-id')
    if shifts:
        shift_context_processors = shifts.first().status
    else:
        shift_context_processors = False

    if auth_user.is_anonymous:
        return {
            'staffpersons': [],
            'audiences': [],
            'students': [],
            'groupstudent': [],
            'disciplines': [],
            'auth_user': auth_user,
            'shift_context_processors': shift_context_processors
        }
    else:
        staffpersons = StaffPerson.objects.filter(is_active=True).order_by('name__last_name').exclude(name__first_name='ХОЗНУЖДЫ')
        audiences = Audience.objects.filter(is_active=True).order_by('name')
        students = Student.objects.filter(is_active=True).order_by('name__last_name')

        if auth_user.status == 'student':
            groupstudents = GroupStudents.objects.filter(users=auth_user, is_active=True).order_by('name')
        else:
            groupstudents = GroupStudents.objects.filter(is_active=True).order_by('name')

        disciplines = Discipline.objects.filter(is_active=True).order_by('name')


        return {
                'staffpersons': staffpersons,
                'audiences': audiences,
                'students': students,
                'groupstudent': groupstudents,
                'disciplines': disciplines,
                'auth_user': auth_user,
                'shift_context_processors': shift_context_processors,
                }