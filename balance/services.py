from datetime import datetime
import secrets
from django.db.models import Sum, Q

from balance.models import Balance, Subscription
from config.settings import ADMIXTURE_SIZE
from mailing.models import Lesson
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
            # subscription.count_visits = subscription.count_visits + 1
            # subscription.save()
        else:
            amount = -price * (100 - float(student.discount)) / 100
            subscription = None

        Balance.objects.create(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=student.name,
            amount=amount,
            subscription=subscription,
            lesson=lesson
        )
        if subscription:
            subscription.count_visits = Balance.objects.filter(subscription=subscription).count()
            subscription.save()

        # Добавляется в список для подсчета зп работника. Зп зависит от кол-ва учеников на уроке без абонемента.
        # Можно заменить на обычный count_user += 1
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
            # subscription.count_visits = subscription.count_visits + 1
            # subscription.save()
        else:
            amount = -price * (100 - float(student.discount)) / 100
            subscription = None

        Balance.objects.create(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=user,
            amount=amount,
            subscription=subscription,
            lesson=lesson
        )
        if subscription:
            subscription.count_visits = Balance.objects.filter(subscription=subscription).count()
            subscription.save()

        # Добавляется в список для подсчета зп работника. Зп зависит от кол-ва учеников на уроке без абонемента.
        # Можно заменить на обычный count_user += 1
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=user,
            amount=amount,
            subscription=subscription,
            lesson=lesson
        ))

    if staffperson:
        Balance.objects.create(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=staffperson.name,
            amount=(price * (len(list_for_bulk_create) - count_subscription)) * float(staffperson.salary) / 100,
            lesson=lesson
        )
        # list_for_bulk_create.append(Balance(
        #     date_lesson=lesson.date_lesson,
        #     time_lesson=lesson.time_lesson,
        #     user=staffperson.name,
        #     amount=(price * (len(list_for_bulk_create) - count_subscription)) * float(staffperson.salary) / 100,
        #     lesson=lesson
        # ))

    # Balance.objects.bulk_create(list_for_bulk_create)

    return True


def update_balance(lesson, student_list, group_list, staffperson, price):
    """ Обновляем записи в таблице Balance """
    balance_list = Balance.objects.filter(lesson=lesson)
    subscription_id = balance_list.values_list('subscription', flat=True)
    subscription_id_set = set(subscription_id)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
    create_balance(lesson, student_list, group_list, staffperson, price)

    # Обновляем данные в таблице Subscription
    subscription_count_visits_update(subscription_id_set)
    return True


def delete_balance(lesson):
    """ Удаляем записи из таблицы Balance """
    balance_list = Balance.objects.filter(lesson=lesson)
    subscription_id = balance_list.values_list('subscription', flat=True)
    subscription_id_set = set(subscription_id)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Обновляем данные в таблице Subscription
    subscription_count_visits_update(subscription_id_set)
    return True


def delete_balance_period_lesson(lesson_list_pk):
    """ Удаляем записи из таблицы Balance периодических уроков """
    balance_list = Balance.objects.filter(lesson__pk__in=lesson_list_pk)
    subscription_id = balance_list.values_list('subscription', flat=True)
    subscription_id_set = set(subscription_id)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Обновляем данные в таблице Subscription
    subscription_count_visits_update(subscription_id_set)
    return True


def subscription_count_visits_update(subscription_id_set):
    """ Обновляем количество посещений по абонементу при изменении в уроках """
    subscription_id_list = list(subscription_id_set)

    subscription_list = Subscription.objects.filter(pk__in=subscription_id_list)
    for subscription in subscription_list:
        subscription.count_visits = Balance.objects.filter(subscription=subscription).count()
        subscription.save()

        # Если есть уроки на будущее с момента покупки абонемента, подходящие под освободившийся абонемент, то распределяем этот абонемент на будущие уроки
        # new_distribution_subscription(subscription)

    return True


def new_distribution_subscription(subscription):
    """ Распределение абонемента на будущий урок, если освободилось посещение в абонементе и есть урок на будущее с даты покупки абонемента """
    student = subscription.student
    discipline = subscription.discipline
    staff = subscription.staff
    date_bay_subscription = subscription.date_bay

    # Ищем подходящий баланс для применения к нему Абонемента
    find_balance = Balance.objects.filter(user=student.name, lesson__staffPerson=staff, lesson__discipline=discipline, subscription=None, date_lesson__gte=date_bay_subscription).order_by('date_lesson', 'time_lesson').first()

    # Если есть подходящий Баланс, то получаем Урок этого Баланса и обновляем Балансы по уроку.
    if find_balance:
        lesson = find_balance.lesson

        balance_list = Balance.objects.filter(lesson=lesson)
        student_list = lesson.student.all()
        group_list = lesson.groupstudents.all()
        staffperson = lesson.staffPerson
        price = lesson.price


        # lessons = Lesson.objects.filter(discipline=discipline, staffPerson=staff, student=student, date_lesson__gte=date_bay_subscription, is_active=False).order_by('date_lesson', 'time_lesson')
        # for lesson in lessons:
        #     balances = lesson.balance_lesson.filter(user__status='student', subscription=None)

        # Удаляем записи в таблице Balance
        balance_list.delete()

        # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
        create_balance(lesson, student_list, group_list, staffperson, price)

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





