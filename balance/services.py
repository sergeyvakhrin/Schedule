from datetime import datetime
import secrets
from django.db.models import Sum, Q

from balance.models import Balance, Subscription
from config.settings import ADMIXTURE_SIZE
from users.models import User


def create_balance(lesson, student_list, group_list, staffperson, price):
    """ Делаем запись в модели Balance """
    list_for_bulk_create = []

    count_subscription = 0

    for student in student_list:
        subscription = Subscription.objects.filter(student=student, staff=staffperson, discipline=lesson.discipline, is_active=False).order_by('created_at').first()

        if subscription:
            amount = 0
            count_subscription += 1
            subscription.count_visits = subscription.count_visits + 1
            subscription.save()
        else:
            amount = -price * (100 - float(student.discount)) / 100
            subscription = None

        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=student.name,
            amount=amount,
            subscription=subscription,
            lesson=lesson
        ))

    users_id = []
    for group in group_list:
        users_group = group.users.all().values_list('id', flat=True)
        users_id.extend(users_group)
    users_id = set(users_id)
    users_id = list(users_id)
    users = User.objects.filter(pk__in=users_id)
    for user in users:

        subscription = Subscription.objects.filter(student=user.student, staff=staffperson, discipline=lesson.discipline, is_active=False).order_by('date_lesson', 'time_lesson').first()
        if subscription:
            amount = 0
            count_subscription += 1
            subscription.count_visits = subscription.count_visits + 1
            subscription.save()
        else:
            amount = -price * (100 - float(student.discount)) / 100
            subscription = None

        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=user,
            amount=amount,
            subscription=subscription,
            lesson=lesson
        ))

    if staffperson:
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=staffperson.name,
            amount=(price * (len(list_for_bulk_create) - count_subscription)) * float(staffperson.salary) / 100,
            lesson=lesson
        ))

    Balance.objects.bulk_create(list_for_bulk_create)

    return True


def update_balance(lesson, student_list, group_list, staffperson, price):
    """ Обновляем записи в таблице Balance """
    balance_list = Balance.objects.filter(lesson=lesson)

    subscription_count_visits_update(balance_list)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
    create_balance(lesson, student_list, group_list, staffperson, price)
    return True


def delete_balance(lesson):
    """ Удаляем записи из таблицы Balance """
    balance_list = Balance.objects.filter(lesson=lesson)

    subscription_count_visits_update(balance_list)

    # Удаляем записи в таблице Balance
    balance_list.delete()
    return True


def delete_balance_period_lesson(lesson_list_pk):
    """ Удаляем записи из таблицы Balance периодических уроков """
    balance_list = Balance.objects.filter(lesson__pk__in=lesson_list_pk)
    print('На удаление:', balance_list)

    subscription_count_visits_update(balance_list)

    # Удаляем записи в таблице Balance
    balance_list.delete()
    return True


def subscription_count_visits_update(balance_list):
    """ Обновляем количество посещений по абонементу при изменении в уроках """
    for balance in balance_list:
        print('Перебор "списка на удаление":', balance, balance.subscription)
        if balance.subscription:
            print(balance.subscription)
            # Если есть уроки на будущее с момента покупки абонемента, подходящие под освободившийся абонемент, то распределяем этот абонемент на будущие уроки
            # future_balance = Balance.objects.filter(user=balance.user, subscription=None, ...).order_by('date_lesson', 'time_lesson').first()
            #
            # if future_balance:
            #     future_balance.subscription = balance.subscription
            #     future_balance.amount = 0
            #     future_balance.save()
            #     continue

            subscription = balance.subscription
            subscription.count_visits -= 1
            subscription.save()

    return True


def get_balance(user):
    """ Получаем текущий баланс """
    datetime_now = datetime.now()
    date_now = datetime_now.date()
    time_now = datetime_now.time()

    # if Balance.objects.filter(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True).exists():
    #     lesson_is_active = Balance.objects.filter(Q(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True) | Q(user=user, lesson=None)).aggregate(Sum('amount')).get('amount__sum')
    # else:
    #     lesson_is_active = 0

    balance_user = Balance.objects.filter(user=user)
    if balance_user:
        balance_user_all = balance_user.aggregate(Sum('amount')).get('amount__sum')
    else:
        balance_user_all = 0

    balance_user_lesson_is_active = Balance.objects.filter(Q(user=user, date_lesson__lte=date_now, time_lesson__lte=time_now, lesson__is_active=True) | Q(user=user, lesson=None))
    if balance_user_lesson_is_active:
        lesson_is_active = balance_user_lesson_is_active.aggregate(Sum('amount')).get('amount__sum')
    else:
        lesson_is_active = 0


    user.debt = lesson_is_active
    user.cash_balance = balance_user_all
    user.save()

    return True


def add_admixture(obj): # TODO: Добавить соль в телеграм
    """ Добавляем примесь в приватные данные """
    admixture = secrets.token_hex(ADMIXTURE_SIZE)
    pass_email = obj.password if obj.password else 'Укажите тут пароль для приложений от почты!'
    telegram_bot_token = obj.telegram_bot_token if obj.telegram_bot_token else 'Укажите тут токен доступа к Телеграм боту! Он потребуется для рассылки сообщений желающим получать обновления на Телеграм.'
    obj.password = pass_email
    obj.telegram_bot_token = telegram_bot_token
    if len(pass_email) <= 16:
        obj.password = f'{pass_email}{admixture}'
    if len(telegram_bot_token) <= 46:
        obj.telegram_bot_token = f'{telegram_bot_token}{admixture}'
    obj.save()
    return True





