from datetime import datetime
import secrets
from django.db.models import Sum, Q
from django.db import connection

from balance.models import Balance, Subscription, OpenShift, BalanceSave, CashRegister, ConfigSchool
from config.settings import ADMIXTURE_SIZE
from mailing.models import Lesson
from users.models import User, CHOICES_USER

from django.http import HttpResponse
import openpyxl
from openpyxl import Workbook
from openpyxl import load_workbook

import requests
import json


def create_balance(lesson, student_list, group_list, staffperson, price, subscription_id_set=None):
    """ Делаем запись в модели Balance """
    list_for_bulk_create = []

    count_subscription = 0

    if subscription_id_set:
        subscription_count_visits_update(subscription_id_set)

    # print("\n\nНОВЫЙ ИЛИ ОБНОВЛЯЕМЫЙ УРОК!!!!")
    for student in student_list:
        # print("\nРаботаем с учеником:", student)

        subscription = Subscription.objects.filter(student=student, staff=staffperson, discipline=lesson.discipline, is_active=False, date_bay__lte=lesson.date_lesson, for_delete=False).order_by('date_bay').first()

        if subscription:
            # print("Найден абонемент!!!", subscription.student, "Посещений использовано:", subscription.count_visits, subscription.pk)
            amount = 0
            count_subscription += 1
        else:
            # print("Нет абонемента на урок!!!")
            amount = -price * (100 - float(student.discount)) / 100
            subscription = None

        type_lesson = False
        new_balance = Balance.objects.create(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=student.name,
            amount=amount,
            subscription=subscription,
            lesson=lesson,
            type_lesson=type_lesson
        )
        # print("Новый баланс с абонементом:", new_balance.subscription)
        if subscription:
            subscription.count_visits = Balance.objects.filter(subscription=subscription, payroll=False).count()
            # print('Обновлено кол-во посещений:', subscription.count_visits)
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

        # subscription = Subscription.objects.filter(student=user.student, staff=staffperson, discipline=lesson.discipline, is_active=False).order_by('date_lesson', 'time_lesson').first()
        # if subscription:
        #     amount = 0
        #     count_subscription += 1
        # else:
        #     amount = -price * (100 - float(student.discount)) / 100
        #     subscription = None

        # try: # TODO: по хорошему, нужно переделать Группы, связать с таблицей Student, а не с User
        # TODO: Либо нужно добавить автоматическую проверку присутствия и создание пользователя в таблице Student
        amount = -price * (100 - float(user.student.discount)) / 100 # TODO: Если каким-то волшебным образом пользователь со статусом student не попадет в группу Student, то в этом месте программа упадет
        subscription = None
        type_lesson = True
        Balance.objects.create(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=user,
            amount=amount,
            subscription=subscription,
            lesson=lesson,
            type_lesson=type_lesson
        )

        # if subscription:
        #     subscription.count_visits = Balance.objects.filter(subscription=subscription).count()
        #     subscription.save()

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
        # except:
        #     print("Пользователь не студент!!! Отсутствует в таблице ")

    if subscription_id_set:
        subscription_count_visits_update(subscription_id_set)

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

    # Обновляем данные в таблице Subscription
    subscription_count_visits_update(subscription_id_set)

    # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
    create_balance(lesson, student_list, group_list, staffperson, price)

    # Обновляем данные в таблице Subscription
    subscription_list = subscription_count_visits_update(subscription_id_set)

    new_distribution_subscription(subscription_list)
    return True


def delete_balance(lesson):
    """ Удаляем записи из таблицы Balance """
    balance_list = Balance.objects.filter(lesson=lesson)
    subscription_id = balance_list.values_list('subscription', flat=True)
    subscription_id_set = set(subscription_id)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Обновляем данные в таблице Subscription
    subscription_list = subscription_count_visits_update(subscription_id_set)

    new_distribution_subscription(subscription_list)
    return True


def delete_balance_period_lesson(lesson_list_pk):
    """ Удаляем записи из таблицы Balance периодических уроков """
    balance_list = Balance.objects.filter(lesson__pk__in=lesson_list_pk)
    subscription_id = balance_list.values_list('subscription', flat=True)
    subscription_id_set = set(subscription_id)

    # Удаляем записи в таблице Balance
    balance_list.delete()

    # Обновляем данные в таблице Subscription
    subscription_list = subscription_count_visits_update(subscription_id_set)

    new_distribution_subscription(subscription_list)
    return True


def subscription_count_visits_update(subscription_id_set):
    """ Обновляем количество посещений по абонементу при изменении в уроках """
    subscription_id_list = list(subscription_id_set)
    # print("\nID Абонементов на обновление кол-ва посещений:", subscription_id_list)

    subscription_list = Subscription.objects.filter(pk__in=subscription_id_list)
    # print("Абонементы на обновление кол-ва посещений:", subscription_list)
    for subscription in subscription_list:
        # print('Работаем с абонементом:', subscription)
        subscription.count_visits = Balance.objects.filter(subscription=subscription, payroll=False).count()
        # print("Пересчитали кол-во посещений по абонементу:", subscription.count_visits)
        subscription.save()

    return subscription_list


def update_balance_when_update_subscription(subscription):
    """ Обновление баланса при изменении в абонементе """

    balance_to_update = Balance.objects.filter(subscription=subscription, payroll=False)
    if balance_to_update:
        lessons_balance_to_update_id = balance_to_update.values_list('lesson', flat=True)
        # print('update_balance_when_update_subscription','/', 'lessons_balance_to_update_id', lessons_balance_to_update_id)
        lessons_balance_to_update = Lesson.objects.filter(pk__in=lessons_balance_to_update_id)

        for lesson in lessons_balance_to_update:
            student_list = lesson.student.all()
            group_list = lesson.groupstudents.all()
            staffperson = lesson.staffPerson
            price = lesson.price

            update_balance(lesson, student_list, group_list, staffperson, price)

            return lessons_balance_to_update

    else:
        # print("\nБалансы с таким Абонементом не найдены!!!")
        new_distribution_subscription([subscription])

    return []


def update_cash_register_when_update_subscription(subscription):
    """ Обновление записи в кассе при изменении абонемента """
    cash_register = CashRegister.objects.filter(subscription=subscription).first()

    cash_register.date_lesson = subscription.date_bay
    cash_register.user = subscription.student.name
    cash_register.type_amount = subscription.type_amount
    cash_register.amount = subscription.price
    cash_register.balance = subscription.balance_set.get(subscription=subscription)

    cash_register.save()

    return True


def update_cash_register_when_update_balance(balance):
    """ Обновление записи в кассе при изменении баланса """
    cash_register = CashRegister.objects.filter(balance=balance).first()

    cash_register.user = balance.user
    cash_register.type_amount = balance.type_amount
    cash_register.amount = balance.amount

    cash_register.save()

    return True


def new_distribution_subscription(subscription_list):
    """ Распределение абонемента на будущий урок, если освободилось посещение в абонементе и есть урок на будущее с даты покупки абонемента  и на этот урок не распределен другой абонемент """

    for subscription in subscription_list:
        # Если есть уроки на будущее с момента покупки абонемента, подходящие под освободившийся абонемент, то распределяем этот абонемент на будущие уроки
        if not subscription.is_active:
            # print('\nПошли искать уроки подходящие под абонемент для перераспределения:', subscription, subscription.student, subscription.date_bay)

            student = subscription.student
            # print("Получили студента из абонемента:", student)
            discipline = subscription.discipline
            staff = subscription.staff
            date_bay_subscription = subscription.date_bay

            # Ищем подходящий баланс для применения к нему Абонемента
            find_balance = Balance.objects.filter(user=student.name, lesson__staffPerson=staff, lesson__discipline=discipline, subscription=None, type_lesson=False, date_lesson__gte=date_bay_subscription, payroll=False).order_by('date_lesson', 'time_lesson').first()

            # Если есть подходящий Баланс, то получаем Урок этого Баланса и обновляем Балансы по уроку.
            if find_balance:
                # print("Нашли запись в Балансе, подходящую под абонемент:", find_balance.date_lesson, find_balance.subscription)
                lesson = find_balance.lesson
                # print("Нашли урок, подходящий под абонемент:", lesson, lesson.date_lesson)

                balance_list = Balance.objects.filter(lesson=lesson)
                # print("Получили все записи в Балансе по этому уроку для пересоздания:", balance_list)
                student_list = lesson.student.all()
                group_list = lesson.groupstudents.all()
                staffperson = lesson.staffPerson
                price = lesson.price

                # Удаляем записи в таблице Balance
                subscription_id = balance_list.values_list('subscription', flat=True)
                subscription_id_set = set(subscription_id)
                balance_list.delete()
                # print("Удалили все найденные записи в Балансе по этому Уроку:", balance_list)

                # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
                # print("\nПошил создавать новые записи в Балансе по найденному уроку для перераспределения Абонемента!!!")
                create_balance(lesson, student_list, group_list, staffperson, price, subscription_id_set)

            else:
                print('Подходящий баланс не нашелся для подстановки абонемента!!!')

    return True


def distribution_subscription(subscription):
    """ Распределение абонемента на будущие уроки, есть урок на будущее с даты покупки абонемента, и на этот урок не распределен другой абонемент """

    # print('\nПошли искать уроки подходящие под абонемент для перераспределения:', subscription, subscription.student, subscription.date_bay, subscription.pk)

    student = subscription.student
    # print("Получили студента из абонемента:", student)
    discipline = subscription.discipline
    staff = subscription.staff
    date_bay_subscription = subscription.date_bay

    # Ищем подходящий баланс для применения к нему Абонемента
    find_balances = Balance.objects.filter(user=student.name, lesson__staffPerson=staff, lesson__discipline=discipline, subscription=None, type_lesson=False, date_lesson__gte=date_bay_subscription, payroll=False).order_by('date_lesson', 'time_lesson')

    for find_balance in find_balances:
        # Если есть подходящий Баланс, то получаем Урок этого Баланса и обновляем Балансы по уроку.
        if find_balance:
            # print("Нашли запись в Балансе, подходящую под абонемент:", find_balance.date_lesson, find_balance.subscription)
            lesson = find_balance.lesson
            # print("Нашли урок, подходящий под абонемент:", lesson, lesson.date_lesson)

            balance_list = Balance.objects.filter(lesson=lesson)
            # print("Получили все записи в Балансе по этому уроку для пересоздания:", balance_list)
            student_list = lesson.student.all()
            group_list = lesson.groupstudents.all()
            staffperson = lesson.staffPerson
            price = lesson.price

            # Удаляем записи в таблице Balance
            subscription_id = balance_list.values_list('subscription', flat=True)
            subscription_id_set = set(subscription_id)
            # print('subscription_id_set', subscription_id_set)
            balance_list.delete()
            # print("Удалили все найденные записи в Балансе по этому Уроку:", balance_list)

            # Создаем новые записи в таблице Balance и плюсуем балансы пользователей
            # print("\nПошил создавать новые записи в Балансе по найденному уроку для перераспределения Абонемента!!!")
            create_balance(lesson, student_list, group_list, staffperson, price, subscription_id_set)

        else:
            print('Подходящий баланс не нашелся для подстановки абонемента!!!')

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


def add_admixture(obj):
    """ Добавляем примесь в приватные данные """
    admixture = secrets.token_hex(ADMIXTURE_SIZE)
    pass_email = obj.password if obj.password else 'Укажите тут пароль для приложений от почты!'
    telegram_bot_token = obj.telegram_bot_token if obj.telegram_bot_token else 'Укажите тут токен доступа к Телеграм боту! Он потребуется для рассылки сообщений желающим получать обновления на Телеграм.'
    smsaero_api_key = obj.smsaero_api_key if obj.smsaero_api_key else 'Укажите тут api токен с сайта smsaero.ru.'
    obj.password = pass_email
    obj.telegram_bot_token = telegram_bot_token
    obj.smsaero_api_key = smsaero_api_key
    if len(pass_email) <= 20:
        obj.password = f'{pass_email}{admixture}'
    if len(telegram_bot_token) <= 46:
        obj.telegram_bot_token = f'{telegram_bot_token}{admixture}'
    if len(smsaero_api_key) <= 32:
        obj.smsaero_api_key = f'{smsaero_api_key}{admixture}'
    obj.save()
    return True


def shift_validate():
    """ Проверка открытия смены """
    shifts = OpenShift.objects.all().order_by('-id')
    if shifts:
        return shifts.first().status
    else:
        return False


def get_date(date_form):
    """ Получаем месяц и год для расписания """
    if date_form and date_form != 'Время':
        date_form = date_form.replace(' ', '')
        date_form = date_form.replace('.', '')
        date_form = date_form.replace('-', '')
        return datetime.strptime(date_form, '%Y%m%d').date()
    return datetime.now().date()


def balance_save(filter_data, amount_type=None): # TODO: Переделать этот ужас!!!!!!!!!!!
    """ Сохранение отчета в базу """

    BalanceSave.objects.all().delete()
    with connection.cursor() as cursor:
        cursor.execute(f'TRUNCATE TABLE balance_balancesave RESTART IDENTITY CASCADE;')


    save_list = []
    for item in filter_data:

        if amount_type is None:
            if item.lesson:
                if item.lesson.is_active:
                    event = f'Урок {item.lesson} завершен'
                else:
                    event = f'Урок {item.lesson} не проведен'
            else:
                if item.user.status == 'student':
                    event = 'Внесение'
                else:
                    if item.subscription:
                        event = 'Начисление'
                    else:
                        event = 'Выплата'
        else:
            event = None

        if amount_type is None:
            if item.user.status == 'student':
                user = f'Учащийся {item.user}'
            else:
                user = f'Работник {item.user.user_staff} {item.user.user_staff.salary}%'
        else:
            user = item.get('user')
            if user.status == 'student':
                user = f'Учащийся {user}'
            else:
                user = f'Работник {user.user_staff} {user.user_staff.salary}%'

        if amount_type is None:
            if item.subscription:
                type_event = f'{item.subscription}'
            else:
                type_event = f'{item.type_amount}'
            if item.type_lesson:
                type_event = 'Урок для группы'
            if not item.subscription and item.amount == 0:
                type_event = 'Урок с абонементом'
        else:
            type_event = None

        if amount_type is None:
            amount = f'{item.amount}'
        else:
            amount = f'{item.get('amounts')}'

        if amount_type is None:
            save_list.append(BalanceSave(date_data=f'{item.date_lesson.day}.{item.date_lesson.month}.{item.date_lesson.year}',
                                        time_data=item.time_lesson if item.time_lesson else None,
                                        event=event,
                                        user=user,
                                        type_event=type_event,
                                        amount=amount
                                        )
            )
        else:
            save_list.append(BalanceSave(date_data=item.get('date_lesson'),
                                         time_data=None,
                                         event=None,
                                         user=user,
                                         type_event=None,
                                         amount=amount
                                         )
            )

    BalanceSave.objects.bulk_create(save_list)

    return True


def cash_register_save(filter_data, amount_type=None): # TODO: Переделать этот ужас!!!!!!!!!!!
    """ Сохранение отчета в базу """

    BalanceSave.objects.all().delete()
    with connection.cursor() as cursor:
        cursor.execute(f'TRUNCATE TABLE balance_balancesave RESTART IDENTITY CASCADE;')

    save_list = []
    for item in filter_data:

        if item.user.status == 'student':
            if item.subscription:
                event = 'Покупка абонемента'
            else:
                event = 'Внесение'
        else:
            event = 'Выплата'

        if item.user.status == 'student':
            user = f'Учащийся {item.user}'
        else:
            user = f'Работник {item.user.user_staff} {item.user.user_staff.salary}%'

        if item.subscription:
            type_event = item.subscription
        else:
            type_event = item.type_amount

        amount = item.amount

        save_list.append(BalanceSave(date_data=f'{item.date_lesson.day}.{item.date_lesson.month}.{item.date_lesson.year}',
                                    time_data=item.time_lesson,
                                    event=event,
                                    user=user,
                                    type_event=type_event,
                                    amount=amount
                                    )
        )


    BalanceSave.objects.bulk_create(save_list)

    return True


def save_xls(request):
    """ Сохранение баланса в Excel """
    save_data = BalanceSave.objects.all()
    summa = save_data.aggregate(Sum('amount')).get('amount__sum')

    balance_exclude_lesson_false = BalanceSave.objects.all().exclude(event__icontains='не проведен')
    summa_exclude_lesson_false = balance_exclude_lesson_false.aggregate(Sum('amount')).get('amount__sum')

    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename="report.xlsx"'

    wb = load_workbook('balance.xlsx')
    ws = wb.active
    ws.title = "Balance"

    # Add headers
    headers = ["Дата", "Время", "Урок", "Пользователь", "Тип оплаты", "Сумма"]
    ws.append(headers)

    # Add data from the model
    for balance in save_data:
        ws.append(
            [balance.date_data, balance.time_data, balance.event, balance.user, balance.type_event, balance.amount])
    if summa != summa_exclude_lesson_false:
        ws.append(["", "", "", "", "Сумма с учетом запланированных уроков", summa])
    ws.append(["", "", "", "", "Сумма текущая", summa_exclude_lesson_false])

    # Save the workbook to the HttpResponse
    wb.save(response)

    return response


def get_balance_smsaero():
    """ Получает денежный остаток на smsaero.ru """
    configschool = ConfigSchool.objects.first()
    if configschool:
        email_smsaero = configschool.email_smsaero
        smsaero_api_key = configschool.smsaero_api_key[:32]
        send_url = f'https://{email_smsaero}:{smsaero_api_key}@gate.smsaero.ru/v2/balance'

        try:
            if email_smsaero is not None and smsaero_api_key is not None:
                response = requests.request("GET", send_url)
                response = json.loads(response.text)
                if response.get('data'):
                    return response.get('data').get('balance')
        except:
            return 0
    return 0
