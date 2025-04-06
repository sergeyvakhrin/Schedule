from datetime import datetime

from django.db.models import Sum, Q

from balance.models import Balance
from users.models import User


def create_balance(lesson, student_list, group_list, staffperson, price):
    """ Делаем запись в модели Balance """
    list_for_bulk_create = []
    for student in student_list:
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=student.name,
            amount=-price * (100 - float(student.discount)) / 100,
            lesson=lesson
        ))
        student.name.cash_balance -= price * (100 - float(student.discount)) / 100
        student.name.save()

    users_id = []
    for group in group_list:
        users_group = group.users.all().values_list('id', flat=True)
        users_id.extend(users_group)
    users_id = set(users_id)
    users_id = list(users_id)
    users = User.objects.filter(pk__in=users_id)
    for user in users:
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=user,
            amount=-price * (100 - float(user.student.discount)) / 100,
            lesson=lesson
        ))
        user.cash_balance -= price * (100 - float(user.student.discount)) / 100
        user.save()

    if staffperson:
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=staffperson.name,
            amount=(price * len(list_for_bulk_create)) * float(staffperson.salary) / 100,
            lesson=lesson
        ))
        staffperson.name.cash_balance += (price * (len(list_for_bulk_create)-1) * float(staffperson.salary)) / 100
        staffperson.name.save()

    Balance.objects.bulk_create(list_for_bulk_create)
    return True


def update_balance(lesson, student_list, group_list, staffperson, price):
    """ Обновляем записи в таблице Balance """
    balance_list = Balance.objects.filter(lesson=lesson)

    # Минусуем балансы пользователей
    for balance in balance_list:
        user = balance.user
        amount = balance.amount
        user.cash_balance -= amount
        user.save()

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
    create_balance(lesson, student_list, group_list, staffperson, price)
    return True


def delete_balance(lesson):
    """ Удаляем записи из таблицы Balance """
    balance_list = Balance.objects.filter(lesson=lesson)

    # Минусуем балансы пользователей
    for balance in balance_list:
        user = balance.user
        amount = balance.amount
        user.cash_balance -= amount
        user.save()

    # Удаляем записи в таблице Balance
    balance_list.delete()
    return True


def delete_balance_period_lesson(lesson_list_pk):
    """ Удаляем записи из таблицы Balance периодических уроков """
    balance_list = Balance.objects.filter(lesson__pk__in=lesson_list_pk)

    # Минусуем балансы пользователей
    for balance in balance_list:
        user = balance.user
        amount = balance.amount
        user.cash_balance -= amount
        user.save()

    # Удаляем записи в таблице Balance
    balance_list.delete()
    return True


def get_balance(user):
    """ Получаем текущий баланс """
    datetime_now = datetime.now()
    date_now = datetime_now.date()
    time_now = datetime_now.time()

    # if Balance.objects.filter(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True).exists():
    #     lesson_is_active = Balance.objects.filter(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True).aggregate(Sum('amount')).get('amount__sum')
    # else:
    #     lesson_is_active = 0
    #
    # if user.status == 'student':
    #     if Balance.objects.filter(user=user, amount__gte=0).exists():
    #         user_amount = Balance.objects.filter(user=user, amount__gte=0).aggregate(Sum('amount')).get('amount__sum')
    #     else:
    #         user_amount = 0
    # else:
    #     if Balance.objects.filter(user=user, amount__lte=0).exists():
    #         user_amount = Balance.objects.filter(user=user, amount__lte=0).aggregate(Sum('amount')).get('amount__sum')
    #     else:
    #         user_amount = 0
    # user.debt = lesson_is_active + user_amount

    if Balance.objects.filter(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True).exists():
        lesson_is_active = Balance.objects.filter(Q(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True) | Q(user=user, lesson=None)).aggregate(Sum('amount')).get('amount__sum')
    else:
        lesson_is_active = 0

    user.debt = lesson_is_active
    user.save()

    return True







