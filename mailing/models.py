from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import datetime as dt

from users.models import User

NULLABLE = {"null": True, "blank": True}
PERCENTAGE_VALIDATOR = [MinValueValidator(0), MaxValueValidator(100)]
CHOICES_TIME_LESSON =  [(None, '------')] + [(dt.time(hour=x), '{:02d}:00'.format(x)) for x in range(9, 21)] # TODO: добавить динамическое формирование в зависимости от продолжительности урока
CHOICES_PERIOD_LESSON = {None: '------', 'Каждый день': 'Каждый день','Каждую неделю': 'Каждую неделю', 'Каждый месяц': 'Каждый месяц'}


class Discipline(models.Model):
    """ Класс для модели вида урока """
    name = models.CharField(max_length=50, verbose_name="Наименование дисциплины", unique=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    price = models.FloatField(verbose_name='Цена базовая за дисциплину', default=0)
    is_active = models.BooleanField(default=True, verbose_name="Преподается")
    avatar = models.ImageField(upload_to="mailing/avatar/", default="mailing/avatar/pic.jpg", verbose_name="Фото",
                               **NULLABLE)

    def __str__(self):
        return f'{self.name}'

    class Meta:
        verbose_name = "Дисциплина"
        verbose_name_plural = "Дисциплины"


class StaffPerson(models.Model):
    """ Класс для модели Работника Школы """
    name = models.OneToOneField(User, verbose_name='Персонал', on_delete=models.CASCADE)
    discipline = models.ForeignKey(Discipline, **NULLABLE, verbose_name='Дисциплина', on_delete=models.SET_NULL)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    salary = models.DecimalField(verbose_name='Процент за урок', max_digits=3, decimal_places=0, default=Decimal(0), validators=PERCENTAGE_VALIDATOR)
    is_active = models.BooleanField(default=True, verbose_name="Работает")

    def __str__(self):
        return f'{self.name.last_name} {self.name.first_name}'

    class Meta:
        verbose_name = "Работник"
        verbose_name_plural = "Работники"


class Student(models.Model):
    """ Класс для модели учащихся """
    name = models.OneToOneField(User, verbose_name='Студент', on_delete=models.CASCADE)
    discipline = models.ManyToManyField(Discipline, **NULLABLE, verbose_name='Дисциплина', related_name='discipline')
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    discount = models.DecimalField(verbose_name='Процент скидки', max_digits=3, decimal_places=0, default=Decimal(0), validators=PERCENTAGE_VALIDATOR)
    is_active = models.BooleanField(default=True, verbose_name="Учится")

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name.last_name} {self.name.first_name}"

    class Meta:
        verbose_name = "Студент"
        verbose_name_plural = "Студенты"
        ordering = ("name",)


class GroupStudents(models.Model):
    """ Класс для модели Группы учащихся """
    name = models.CharField(max_length=100, verbose_name='Название группы', default='Группа', unique=True)
    users = models.ManyToManyField(User, verbose_name='Группа', related_name='group_users')
    discipline = models.ForeignKey('Discipline', **NULLABLE, verbose_name='Дисциплина', on_delete=models.SET_NULL)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    discount = models.DecimalField(verbose_name='Процент скидки', max_digits=3, decimal_places=0, default=Decimal(0),
                                   validators=PERCENTAGE_VALIDATOR)
    is_active = models.BooleanField(default=True, verbose_name="Учится")
    avatar = models.ImageField(upload_to="mailing/avatar/", default="mailing/avatar/pic.jpg", verbose_name="Фото",
                               **NULLABLE)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name}"

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"
        ordering = ("name",)


class Audience(models.Model):
    """ Класс для модели Аудитории """
    CHOICES_AUDIENCE = {"primary": "Синий", "light": "Белый", "success": "Зеленый", "secondary": "Серый",
                        "danger": "Красный", "warning": "Оранжевый", "info": "Голубой", "dark": "Черный"}
    name = models.CharField(max_length=50, verbose_name='Название аудитории', unique=True)
    color = models.CharField(max_length=20, verbose_name='Цвет', choices=CHOICES_AUDIENCE, default='info')
    discipline = models.ForeignKey('Discipline', **NULLABLE, verbose_name='Дисциплина', on_delete=models.SET_NULL)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    is_active = models.BooleanField(default=True, verbose_name="Доступна")
    avatar = models.ImageField(upload_to="mailing/avatar/", default="mailing/avatar/pic.jpg", verbose_name="Фото",
                               **NULLABLE)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name}"

    class Meta:
        verbose_name = "Аудитория"
        verbose_name_plural = "Аудитории"
        ordering = ("name",)


class Lesson(models.Model):
    """ Класс для модели Главного расписания """
    date_lesson = models.DateField(verbose_name="Дата урока")
    time_lesson = models.TimeField(verbose_name="Время урока", choices=CHOICES_TIME_LESSON)
    period = models.CharField(max_length=50, verbose_name='Периодичность урока', choices=CHOICES_PERIOD_LESSON, **NULLABLE)
    discipline = models.ForeignKey(Discipline, verbose_name="Дисциплина", on_delete=models.SET_NULL, **NULLABLE)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    staffPerson = models.ForeignKey(StaffPerson, verbose_name="Преподаватель", on_delete=models.SET_NULL, **NULLABLE)
    audience = models.ForeignKey(Audience, verbose_name="Аудитория", on_delete=models.SET_NULL, **NULLABLE)
    student = models.ManyToManyField(Student, verbose_name="Студент", **NULLABLE, related_name='student_list')
    groupstudents = models.ManyToManyField(GroupStudents, verbose_name="Группа", **NULLABLE, related_name='group_list')
    price = models.FloatField(verbose_name='Цена за данный урок', help_text='Цена для каждого пришедшего на урок.', default=0)
    is_active = models.BooleanField(default=False, verbose_name="Завершен урок")

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.discipline}"

    class Meta:
        verbose_name = "Урок в общем расписании"
        verbose_name_plural = "Уроки в общем расписании"


class ReportLesson(models.Model):
    """ Класс для модели Главного расписания """
    # TODO: Не используется. Расширить модель Lesson для отчетов создания периодических уроков
    date_lesson = models.DateField(verbose_name="Дата урока")
    time_lesson = models.TimeField(verbose_name="Время урока", choices=CHOICES_TIME_LESSON)
    period = models.CharField(max_length=50, verbose_name='Периодичность урока', choices=CHOICES_PERIOD_LESSON, **NULLABLE)
    discipline = models.ForeignKey(Discipline, verbose_name="Дисциплина", on_delete=models.SET_NULL, **NULLABLE)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    staffPerson = models.ForeignKey(StaffPerson, verbose_name="Преподаватель", on_delete=models.SET_NULL, **NULLABLE)
    audience = models.ForeignKey(Audience, verbose_name="Аудитория", on_delete=models.SET_NULL, **NULLABLE)
    student = models.ManyToManyField(Student, verbose_name="Студент", **NULLABLE, related_name='report_student_list')
    groupstudents = models.ManyToManyField(GroupStudents, verbose_name="Группа", **NULLABLE, related_name='report_group_list')
    price = models.FloatField(verbose_name='Цена за данный урок', default=0)
    is_active = models.BooleanField(default=True, verbose_name="Доступен")
    report = models.CharField(max_length=255, verbose_name="Отчет о создании", default='Создан')
    url_to_update = models.TextField(verbose_name='Урл', default='')
    lesson = models.OneToOneField(Lesson, verbose_name='Урок', on_delete=models.SET_NULL, **NULLABLE)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.lesson} {self.report}"

    class Meta:
        verbose_name = "Отчет"
        verbose_name_plural = "Отчеты"



class DateSchedule(models.Model):
    """ Класс для модели Даты для расписания """
    date_schedule = models.DateField(verbose_name="Дата", default=None)
    time_schedule = models.TimeField(verbose_name='Время', default=None)
    # lesson_list = models.ManyToManyField(Lesson, verbose_name="Урок", **NULLABLE, related_name='lesson')
    is_active = models.BooleanField(default=True, verbose_name="Доступен")

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.date_schedule} {self.time_schedule}"

    # def get_lesson(self):
    #     """ Метод для вывода списка ManyToManyField lesson_list в admin панели  """
    #     return ", ".join([lesson.discipline.name for lesson in self.lesson_list.all()])

    class Meta:
        verbose_name = "Дневное расписание"
        verbose_name_plural = "Дневные расписания"


class EmailConfig(models.Model):
    """ Данные организации """
    name = models.CharField(max_length=100, verbose_name='Наименование организации')
    details = models.TextField(verbose_name='Реквизиты организации', **NULLABLE)
    phone = models.CharField(max_length=35, verbose_name="Телефон", **NULLABLE)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    smtp_server = models.CharField("SMTP сервер", max_length=255, default="smtp.mail.ru", help_text='Смотрите настройки на сайте почтовика.')
    port = models.IntegerField("Порт", default=465)
    use_tls = models.BooleanField("Использовать TLS", default=False)
    use_ssl = models.BooleanField("Использовать SSL", default=True)
    username = models.CharField("Логин", max_length=255, default="noreply@example.com", help_text='Для yandex.ru noreply. Для mail.ru noreply@mail.ru')
    password = models.CharField("Пароль", max_length=255, help_text='Пароль для приложений. Заводится отдельно на сайте!!! Не тот по которому простой вход!!!')
    default_sender = models.EmailField("E-mail отправителя", default="noreply@example.com")

    def str(self):
        return f"SMTP: {self.smtp_server}:{self.port}"

    class Meta:
        verbose_name = "Настройки почты"
        verbose_name_plural = "Настройки почты"





# class Message(models.Model):
#     """ Класс для модели Сообщения """
#     title = models.CharField(max_length=100, default="Рассылка", verbose_name="Заголовок", help_text="Введите заголовок")
#     message = models.TextField(verbose_name="Сообщение", help_text="Введите текс")
#     image = models.ImageField(upload_to="blog/", verbose_name="Фото", **NULLABLE, help_text="Загрузите фото")
#     created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
#     update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)
#     owner = models.ForeignKey(User, **NULLABLE, verbose_name='Владелец', help_text='Введите владельца',
#                               on_delete=models.SET_NULL)
#
#     def __str__(self):
#         """ Строковое представление данных """
#         return f"{self.title}"
#
#     class Meta:
#         verbose_name = "Сообщение"
#         verbose_name_plural = "Сообщения"
#         ordering = ("title",)


# class Client(models.Model):
#     """ Класс для модели Клиент """
#     email = models.CharField(max_length=100, verbose_name="Почта для рассылки", help_text='Заполните почту для рассылки')
#     name = models.CharField(max_length=100, verbose_name="ФИО", help_text="Введите имя клиента", **NULLABLE)
#     comment = models.TextField(verbose_name="Комментарий", help_text="Добавьте комментарий", **NULLABLE)
#     owner = models.ForeignKey(User, **NULLABLE, verbose_name='Владелец', help_text='Введите владельца',
#                               on_delete=models.SET_NULL)
#
#     def __str__(self):
#         """ Строковое представление данных """
#         return f"{self.name} {self.email}"
#
#     class Meta:
#         verbose_name = "Клиент"
#         verbose_name_plural = "Клиенты"
#         ordering = ("name",)


# class Mailing(models.Model):
#     """ Класс для модели Рассылки """
#     date_of_first_dispatch = models.DateTimeField(verbose_name="Дата первой отправки", **NULLABLE)
#     periodicity = models.CharField(max_length=1, choices={"D": "Раз в день", "W": "Раз в неделю", "M": "Раз в месяц"}, verbose_name="Периодичность отправки", help_text="Выберите периодичность отправки", **NULLABLE)
#     status = models.CharField(max_length=20, choices={"C": "Создана", "W": "Запущена", "F": "Завершена"}, verbose_name="Статус рассылки")
#     created_at = models.DateTimeField(verbose_name="Дата создания рассылки", auto_now_add=True)
#     update_at = models.DateTimeField(verbose_name="Дата изменения рассылки", auto_now=True)
#     message_id = models.ForeignKey(Message, on_delete=models.CASCADE, verbose_name="Сообщение", help_text="Выберите сообщение", related_name='Mailing')
#     client_list = models.ManyToManyField(Client, verbose_name='Клиенты', help_text='Выберите клиентов для рассылки', related_name='client')
#     owner = models.ForeignKey(User, **NULLABLE, verbose_name='Владелец', help_text='Введите владельца',
#                               on_delete=models.SET_NULL)
#     is_published = models.BooleanField(default=True, verbose_name="Опубликовано", help_text="Отметьте для активации")
#
#     def __str__(self):
#         """ Строковое представление данных """
#         return f"{self.message_id.title}"
#
#     def get_clients(self):
#         """ Метод для вывода списка ManyToManyField client_list в admin панели """
#         return ", ".join([client.email for client in self.client_list.all()])
#
#     class Meta:
#         verbose_name = "Рассылка"
#         verbose_name_plural = "Рассылки"
#         ordering = ("status",)
#         permissions = [
#             ("Can_is_published", "Can is published"),
#         ]

# class Attempt(models.Model):
#     """ Класс для модели Попытки """
#     date_last_attempt = models.DateTimeField(verbose_name="Дата попытки", auto_now=True)
#     status = models.BooleanField(verbose_name="Статус рассылки")
#     server_response = models.CharField(max_length=50, verbose_name="Ответ сервера")
#     mailing_id = models.ForeignKey(Mailing, on_delete=models.CASCADE, verbose_name="Рассылка", help_text="Выберите рассылку", related_name='Attempt')
#     owner = models.ForeignKey(User, **NULLABLE, verbose_name='Владелец', help_text='Введите владельца',
#                               on_delete=models.SET_NULL)
#
#     def __str__(self):
#         """ Строковое представление данных """
#         return f"{self.date_last_attempt}"
#
#     class Meta:
#         verbose_name = "Попытка"
#         verbose_name_plural = "Попытки"
#         ordering = ("status",)



