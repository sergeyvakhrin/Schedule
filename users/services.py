from django.contrib.auth.models import Group

from mailing.models import StaffPerson, Student
from users.models import CHOICES_USER


def create_users(user):
    """ Получает объект user. Создает пользователей staff и student. Присваиваем группы. """
    user.is_active = True
    user.is_staff = False
    user.is_superuser = False
    user.email_confirm = False
    user.phone_confirm = False
    user.tg_confirm = False
    user.save()
    if user.status == CHOICES_USER.get('student') or user.status == "student":
        us = Student.objects.create(name=user)
        print("Создан", user.status, us)
        if Group.objects.filter(name='students').exists():
            group = Group.objects.get(name='students')
            if not group:
                Group.objects.create(name='students')
            user.groups.add(group)

    elif user.status == CHOICES_USER.get('staff') or user.status == "staff":
        us = StaffPerson.objects.create(name=user)
        user.is_staff=True
        user.save()
        print("Создан", user.status, us)
        if Group.objects.filter(name='staff').exists():
            group = Group.objects.get(name='staff')
            if not group:
                Group.objects.create(name='staff')
            user.groups.add(group)

    elif user.status == CHOICES_USER.get('moderator') or user.status == "moderator":
        us = StaffPerson.objects.create(name=user)
        user.is_staff = True
        user.save()
        print("Создан", user.status, us)
        if Group.objects.filter(name='moderators').exists():
            group = Group.objects.get(name='moderators')
            if not group:
                Group.objects.create(name='moderators')
            user.groups.add(group)

