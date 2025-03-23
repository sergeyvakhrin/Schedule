from django.contrib.auth.models import Group

from mailing.models import StaffPerson, Student


def create_users(user):
    """ Получает объект user. Создает пользователей staff и student. Присваиваем группы. """
    user.is_active = True
    user.is_staff = False
    user.is_superuser = False
    user.email_confirm = False
    user.phone_confirm = False
    user.tg_confirm = False

    if user.status == 'Ученик':
        Student.objects.create(name=user)
        if Group.objects.filter(name='students').exists():
            group = Group.objects.get(name='students')
            if not group:
                Group.objects.create(name='students')
            user.groups.add(group)

    elif user.status == 'Работник':
        StaffPerson.objects.create(name=user)
        if Group.objects.filter(name='staff').exists():
            group = Group.objects.get(name='staff')
            if not group:
                Group.objects.create(name='staff')
            user.groups.add(group)

    elif user.status == 'Директор':
        StaffPerson.objects.create(name=user)
        if Group.objects.filter(name='moderators').exists():
            group = Group.objects.get(name='moderators')
            if not group:
                Group.objects.create(name='moderators')
            user.groups.add(group)



