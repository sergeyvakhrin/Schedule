import os

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import datetime as dt
from PIL import Image

from users.models import User


NULLABLE = {"null": True, "blank": True}
PERCENTAGE_VALIDATOR = [MinValueValidator(0), MaxValueValidator(100)]
CHOICES_TIME_LESSON =  [(None, '------')] + [(dt.time(hour=x), '{:02d}:00'.format(x)) for x in range(9, 21)] # TODO: добавить динамическое формирование в зависимости от продолжительности урока
CHOICES_PERIOD_LESSON = {None: '------', 'Каждый день': 'Каждый день','Каждую неделю': 'Каждую неделю', 'Каждый месяц': 'Каждый месяц'}


class Discipline(models.Model):
    """ Класс для модели вида урока """
    name = models.CharField(max_length=50, verbose_name="Наименование дисциплины", unique=True, db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    price = models.FloatField(verbose_name='Цена базовая за дисциплину', default=0, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Преподается", db_index=True)
    avatar = models.ImageField(max_length=500, upload_to="discipline/", default="pic.jpg", verbose_name="Фото",
                               **NULLABLE, db_index=True)

    def __str__(self):
        return f'{self.name}'

    class Meta:
        verbose_name = "Дисциплина"
        verbose_name_plural = "Дисциплины"

    def save(self, *args, **kwargs):
        # Сначала сохраняем объект, чтобы получить файл avatar
        super().save(*args, **kwargs)

        if self.avatar:
            img = Image.open(self.avatar.path)

            # Пример сжатия: изменяем размер, если изображение слишком большое
            max_size = (800, 800)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)

            # Перезаписываем файл сжатым изображением
            img.save(self.avatar.path, optimize=True, quality=70)  # качество 70% для сжатия


class StaffPerson(models.Model):
    """ Класс для модели Работника Школы """
    name = models.OneToOneField(User, verbose_name='Персонал', on_delete=models.CASCADE, related_name='user_staff', db_index=True)
    # name = models.OneToOneField(User, verbose_name='Персонал', on_delete=models.CASCADE, db_index=True)
    discipline = models.ManyToManyField(Discipline, **NULLABLE, verbose_name='Дисциплина',related_name='staff_discipline', db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    salary = models.DecimalField(verbose_name='Процент за урок', max_digits=3, decimal_places=0, default=Decimal(50), validators=PERCENTAGE_VALIDATOR, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Работает", db_index=True)
    start_time = models.TimeField(verbose_name="Начало работы", choices=CHOICES_TIME_LESSON, default='09:00', db_index=True)
    stop_time = models.TimeField(verbose_name="Последний урок", choices=CHOICES_TIME_LESSON, default='20:00', db_index=True)

    def __str__(self):
        return f'{self.name.last_name} {self.name.first_name}'

    class Meta:
        verbose_name = "Работник"
        verbose_name_plural = "Работники"


class Student(models.Model):
    """ Класс для модели учащихся """
    name = models.OneToOneField(User, verbose_name='Студент', on_delete=models.CASCADE, db_index=True)
    discipline = models.ManyToManyField(Discipline, **NULLABLE, verbose_name='Дисциплина', related_name='discipline', db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    discount = models.DecimalField(verbose_name='Процент скидки', max_digits=3, decimal_places=0, default=Decimal(0), validators=PERCENTAGE_VALIDATOR, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Учится", db_index=True)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name.last_name} {self.name.first_name}"

    class Meta:
        verbose_name = "Студент"
        verbose_name_plural = "Студенты"
        ordering = ("name",)


class GroupStudents(models.Model):
    """ Класс для модели Группы учащихся """
    name = models.CharField(max_length=100, verbose_name='Название группы', default='Группа', unique=True, db_index=True)
    users = models.ManyToManyField(User, verbose_name='Состав группы', related_name='group_users', db_index=True)
    discipline = models.ForeignKey('Discipline', **NULLABLE, verbose_name='Дисциплина', on_delete=models.SET_NULL, db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    discount = models.DecimalField(verbose_name='Процент скидки', max_digits=3, decimal_places=0, default=Decimal(0),
                                   validators=PERCENTAGE_VALIDATOR, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Учатся", db_index=True)
    avatar = models.ImageField(max_length=500, upload_to="group/", default="pic.jpg", verbose_name="Фото",
                               **NULLABLE, db_index=True)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name}"

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"
        ordering = ("name",)

    def save(self, *args, **kwargs):
        # Сначала сохраняем объект, чтобы получить файл avatar
        super().save(*args, **kwargs)

        if self.avatar:
            img = Image.open(self.avatar.path)

            # Пример сжатия: изменяем размер, если изображение слишком большое
            max_size = (800, 800)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)

            # Перезаписываем файл сжатым изображением
            img.save(self.avatar.path, optimize=True, quality=70)  # качество 70% для сжатия


class Audience(models.Model):
    """ Класс для модели Аудитории """
    CHOICES_AUDIENCE = {"primary": "Синий", "light": "Белый", "success": "Зеленый", "secondary": "Серый",
                        "danger": "Красный", "warning": "Оранжевый", "info": "Голубой", 'background-color: #808000': 'Оливковый'}
    name = models.CharField(max_length=50, verbose_name='Название аудитории', unique=True, db_index=True)
    color = models.CharField(max_length=100, verbose_name='Цвет', choices=CHOICES_AUDIENCE, default='info', db_index=True)
    discipline = models.ForeignKey('Discipline', **NULLABLE, verbose_name='Дисциплина', on_delete=models.SET_NULL, db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Доступна", db_index=True)
    avatar = models.ImageField(max_length=500, upload_to="audience/", default="pic.jpg", verbose_name="Фото",
                               **NULLABLE, db_index=True)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.name}"

    class Meta:
        verbose_name = "Аудитория"
        verbose_name_plural = "Аудитории"
        ordering = ("name",)

    def save(self, *args, **kwargs):
        # Сначала сохраняем объект, чтобы получить файл avatar
        super().save(*args, **kwargs)

        if self.avatar:
            img = Image.open(self.avatar.path)

            # Пример сжатия: изменяем размер, если изображение слишком большое
            max_size = (800, 800)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)

            # Перезаписываем файл сжатым изображением
            img.save(self.avatar.path, optimize=True, quality=70)  # качество 70% для сжатия


class Lesson(models.Model):
    """ Класс для модели Главного расписания """
    date_lesson = models.DateField(verbose_name="Дата урока", db_index=True)
    time_lesson = models.TimeField(verbose_name="Время урока", choices=CHOICES_TIME_LESSON, db_index=True)
    period = models.CharField(max_length=50, verbose_name='Периодичность урока', choices=CHOICES_PERIOD_LESSON, **NULLABLE, db_index=True)
    discipline = models.ForeignKey(Discipline, verbose_name="Дисциплина", on_delete=models.SET_NULL, **NULLABLE, db_index=True)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE, db_index=True)
    staffPerson = models.ForeignKey(StaffPerson, verbose_name="Преподаватель", on_delete=models.SET_NULL, **NULLABLE, db_index=True)
    audience = models.ForeignKey(Audience, verbose_name="Аудитория", on_delete=models.SET_NULL, **NULLABLE, db_index=True)
    student = models.ManyToManyField(Student, verbose_name="Студент", **NULLABLE, related_name='student_list', db_index=True)
    groupstudents = models.ManyToManyField(GroupStudents, verbose_name="Группа", **NULLABLE, related_name='group_list', db_index=True)
    price = models.FloatField(verbose_name='Цена за данный урок', help_text='Цена для каждого пришедшего на урок.', default=0, db_index=True)
    is_active = models.BooleanField(default=False, verbose_name="Завершен урок")

    add_lesson = models.BooleanField(default=False, verbose_name='Права на добавление урока. Кнопка Добавить')
    disabled_true = models.CharField(max_length=8, default='disabled', verbose_name='Права на на добавление урока. Кнопка Пусто.')
    change_disabled_true = models.CharField(max_length=8, default='disabled', verbose_name='Права на изменение урока. Активность кнопки урока.')

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.discipline}"

    class Meta:
        verbose_name = "Урок в общем расписании"
        verbose_name_plural = "Уроки в общем расписании"
        ordering = ['date_lesson', 'time_lesson', 'audience']
        permissions = [
            ('can_edit_is_active', 'Can edit is_active'),
        ]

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


class SingUpLesson(models.Model):
    """ Модель для записи на уроки """
    user = models.ForeignKey(User, on_delete=models.SET_NULL, verbose_name='Учащийся', **NULLABLE)
    guest = models.CharField(max_length=255, verbose_name='ФИО', **NULLABLE)
    phone = models.CharField(max_length=35, verbose_name='Телефон', **NULLABLE)
    discipline = models.ForeignKey(Discipline, on_delete=models.SET_NULL, verbose_name='Дисциплина урока', **NULLABLE)
    date_lesson = models.DateField(verbose_name='Желаемая дата урока', default=None)
    time_lesson = models.TimeField(verbose_name='Желаемое время урока', choices=CHOICES_TIME_LESSON)
    description = models.TextField(verbose_name="Примечание", **NULLABLE)
    is_active = models.BooleanField(default=False, verbose_name="Запись отработана")
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.date_lesson} {self.time_lesson} {self.discipline}"

    class Meta:
        verbose_name = "Запись на урок"
        verbose_name_plural = "Записи на уроки"

