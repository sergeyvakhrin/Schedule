import datetime

from django.db import models
from django.utils import timezone

from mailing.models import Lesson, Discipline, StaffPerson, Student
from users.models import User


NULLABLE = {"null": True, "blank": True}

QUANTITY_VISITS = {
    5: 5,
    10: 10,
}

TYPE_AMOUNT = {
    None: '-----',
    'cash': 'Наличные',
    'card': 'Карта',
    'bank': 'Расчетный счет',
}


class Subscription(models.Model):
    """ Модель абонементов на посещение """
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE, verbose_name='Дисциплина')
    staff = models.ForeignKey(StaffPerson, on_delete=models.CASCADE, verbose_name='Преподаватель')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, verbose_name='Ученик')
    quantity_visits = models.PositiveIntegerField(verbose_name='На сколько посещений', choices=QUANTITY_VISITS, default=5)
    price = models.PositiveIntegerField(verbose_name='Стоимость абонемента')
    type_amount = models.CharField(max_length=50, verbose_name='Тип оплаты', choices=TYPE_AMOUNT)
    count_visits = models.PositiveIntegerField(verbose_name='Использовано посещений', default=0)
    is_active = models.BooleanField(default=False, verbose_name='Абонемент израсходован')
    date_bay = models.DateField(verbose_name='Дата покупки абонемента', **NULLABLE)
    description = models.TextField(verbose_name="Описание", **NULLABLE, db_index=True)
    for_delete = models.BooleanField(verbose_name='Помечено на удаление', default=False)

    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True, db_index=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True, db_index=True)

    def __str__(self):
        return f'Абонемент №{self.pk}'

    class Meta:
        verbose_name = "Абонемент"
        verbose_name_plural = "Абонементы"

    def save(self, *args, **kwargs):
        """ Автоматическое изменение полей """

        if self.quantity_visits == self.count_visits:
            self.is_active = True
        else:
            self.is_active = False

        super().save(*args, **kwargs)


class Balance(models.Model):
    """ Модель для поступления денег """
    user = models.ForeignKey(User, verbose_name="Пользователь", on_delete=models.PROTECT, **NULLABLE)
    amount = models.FloatField(verbose_name="Сумма", default=0)
    type_amount = models.CharField(max_length=50, verbose_name='Тип оплаты', choices=TYPE_AMOUNT)
    sertificate = models.CharField(max_length=50, verbose_name="Токен сертификата", **NULLABLE)
    lesson = models.ForeignKey(Lesson, verbose_name="Урок", on_delete=models.CASCADE, **NULLABLE, related_name='balance_lesson')
    date_lesson = models.DateField(verbose_name="Дата урока", **NULLABLE)
    time_lesson = models.TimeField(verbose_name="Время урока", **NULLABLE)
    description = models.TextField(verbose_name="Описание", **NULLABLE)
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, verbose_name='Абонемент', **NULLABLE)
    type_lesson = models.BooleanField(verbose_name='Урок для группы', default=False)
    payroll = models.BooleanField(verbose_name='Начисление за купленный абонемент', default=False)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    class Meta:
        verbose_name = "Баланс"
        verbose_name_plural = "Балансы"
        ordering = ['-date_lesson', '-time_lesson']

    def __str__(self):
        return f'{self.user} {self.amount}'


class CashRegister(models.Model):
    """ Модель для хранения операций по кассе """
    date_lesson = models.DateField(verbose_name='Дата', **NULLABLE)
    time_lesson = models.TimeField(verbose_name='Время', **NULLABLE)
    event = models.CharField(max_length=50, verbose_name='Событие', **NULLABLE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, max_length=255, verbose_name='Пользователь', **NULLABLE)
    type_amount = models.CharField(max_length=50, verbose_name='Примечание', **NULLABLE)
    amount = models.FloatField(verbose_name='Сумма')
    balance = models.OneToOneField(Balance, on_delete=models.SET_NULL, verbose_name='Записи в Balance', **NULLABLE)
    subscription = models.OneToOneField(Subscription, on_delete=models.SET_NULL, verbose_name='Запись в Subscription', **NULLABLE)

    class Meta:
        verbose_name = "Движение денег"
        verbose_name_plural = "Движения денег"
        ordering = ['-date_lesson', '-time_lesson']

    def __str__(self):
        return f'{self.date_lesson} {self.time_lesson} {self.event} {self.user} {self.type_amount} {self.amount}'


class OpenShift(models.Model):
    """ Модель для хранения истории открытия и закрытия смены """
    status = models.BooleanField(verbose_name='Статус смены')
    date_shift = models.DateField(verbose_name='Дата открытия/закрытия', **NULLABLE)
    time_shift = models.TimeField(verbose_name='Время открытия/закрытия', **NULLABLE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, verbose_name='Работник', **NULLABLE)
    description = models.TextField(verbose_name="Описание", **NULLABLE, db_index=True)

    class Meta:
        verbose_name = "Смена"
        verbose_name_plural = "Смены"
        ordering = ['-id']

    def __str__(self):
        return f'{self.user} {self.status}'


class BalanceSave(models.Model):
    """ Модель для выгрузки в Excel """
    date_data = models.CharField(max_length=100, verbose_name='Дата')
    time_data = models.TimeField(verbose_name='Время', **NULLABLE)
    event = models.CharField(max_length=255, verbose_name='Событие', **NULLABLE)
    user = models.CharField(max_length=255, verbose_name='Пользователь')
    type_event = models.CharField(max_length=50, verbose_name='Примечание', **NULLABLE)
    amount = models.FloatField(verbose_name='Сумма')

    class Meta:
        verbose_name = "Выгрузка"
        verbose_name_plural = "Выгрузки"

    def __str__(self):
        return f'{self.date_data} {self.time_data} {self.event} {self.user} {self.type_event} {self.amount}'


class ConfigSchool(models.Model):
    """ Данные организации """
    name = models.CharField(max_length=100, verbose_name='Наименование организации')
    inn = models.IntegerField(verbose_name='ИНН', **NULLABLE)
    ogrn = models.IntegerField(verbose_name='ОГРН', **NULLABLE)
    rs = models.IntegerField(verbose_name='Расчетный счет', **NULLABLE)
    bik = models.IntegerField(verbose_name='БИК', **NULLABLE)
    bank = models.CharField(max_length=255, verbose_name='Банк', **NULLABLE)
    ks = models.IntegerField(verbose_name='Корр счет', **NULLABLE)
    address = models.CharField(max_length=255, verbose_name='Адрес', **NULLABLE)
    director = models.CharField(max_length=255, verbose_name='Директор', **NULLABLE)
    buhgalter = models.CharField(max_length=255, verbose_name='Бухгалтер', **NULLABLE)
    okved = models.CharField(max_length=20, verbose_name='ОКВЭД', **NULLABLE)
    phone = models.CharField(max_length=35, verbose_name="Телефон", **NULLABLE)
    description = models.TextField(verbose_name="Описание", default='Описание')
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    period_day = models.PositiveIntegerField(verbose_name="Кол-во создаваемых периодических уроков. Ежедневно.", default=10)
    period_week = models.PositiveIntegerField(verbose_name="Кол-во создаваемых периодических уроков. Еженедельно.", default=10)
    period_month = models.PositiveIntegerField(verbose_name="Кол-во создаваемых периодических уроков. Ежемесячно.", default=5)

    sertificate_reneration = models.PositiveIntegerField(verbose_name="Кол-во генерируемых сертификатов за один раз.", default=10)

    telegram_bot_token = models.CharField(max_length=255, verbose_name='Токен Телеграм Бота', **NULLABLE)

    smtp_server = models.CharField(verbose_name="SMTP сервер", max_length=255, default="smtp.mail.ru", help_text='Смотрите настройки на сайте почтовика.')
    port = models.IntegerField(verbose_name="Порт", default=465)
    use_tls = models.BooleanField(verbose_name="Использовать TLS", default=False)
    use_ssl = models.BooleanField(verbose_name="Использовать SSL", default=True)
    username = models.CharField(verbose_name="Логин", max_length=255, default="noreply@example.com", help_text='Для yandex.ru noreply. Для mail.ru noreply@mail.ru')
    password = models.CharField(verbose_name="Пароль", max_length=255, help_text='Пароль для приложений. Заводится отдельно на сайте!!! Не тот по которому простой вход!!!', **NULLABLE)
    default_sender = models.EmailField(verbose_name="E-mail отправителя", default="noreply@example.com")

    smsaero_api_key = models.CharField(max_length=255, verbose_name='Токен smsaero.ru', **NULLABLE)
    email_smsaero = models.EmailField(verbose_name='Почта указанная при регистрации на smsaero.ru', **NULLABLE)
    balance_smsaero = models.FloatField(verbose_name='Остаток денег на балансе smsaero.ru', default=0)

    time_sms = models.TimeField(verbose_name='Время отправки смс о назначенных на завтра уроках', default='17:00:00')
    last_send_sms = models.DateTimeField(verbose_name='Последняя отправка смс', **NULLABLE)

    def str(self):
        return f"{self.name}"

    class Meta:
        verbose_name = "Настройка"
        verbose_name_plural = "Настройки"


