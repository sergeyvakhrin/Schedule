import pytz
from IPython.core.magic_arguments import defaults
from django.contrib.auth.models import AbstractUser
from django.db import models

from PIL import Image


NULLABLE = {"null": True, "blank": True}
CHOICES_USER = {
        "student": "Ученик",
        "staff": "Учитель",
        "moderator": "Администратор",
        "director": "Директор"
    }

CHOICES_STAFF = {
        "staff": "Учитель",
        "moderator": "Администратор",
        "director": "Директор"
    }


class User(AbstractUser):
    """ Класс для модели пользователей """
    username = None

    email = models.EmailField(unique=True, verbose_name="Почта", db_index=True)
    phone = models.CharField(max_length=35, verbose_name="Телефон", **NULLABLE, db_index=True)
    tg_name = models.CharField(max_length=50, verbose_name='Имя в Телеграм @', **NULLABLE, db_index=True)
    tg_id = models.CharField(max_length=50, verbose_name='Телеграм ID', **NULLABLE, db_index=True)
    avatar = models.ImageField(max_length=500, upload_to='users/', default="pic.jpg", verbose_name="Фото", **NULLABLE, db_index=True)
    date_of_birth = models.DateField(verbose_name="Дата рождения", **NULLABLE, db_index=True)
    country = models.CharField(max_length=50, verbose_name="Страна", choices=pytz.country_names.items(), **NULLABLE, db_index=True)
    status = models.CharField(max_length=20, verbose_name='Статус', choices=CHOICES_USER, default='student')
    email_confirm = models.BooleanField(default=False, verbose_name='Получать оповещения на почту', db_index=True)
    phone_confirm = models.BooleanField(default=True, verbose_name='Получать оповещения по смс', db_index=True)
    tg_confirm = models.BooleanField(default=False, verbose_name='Получать оповещения на Телеграм', db_index=True)
    debt = models.FloatField(verbose_name='Баланс', default=0, db_index=True)
    cash_balance = models.FloatField(verbose_name='Запланированный баланс', default=0, db_index=True)
    is_active = models.BooleanField(default=True, verbose_name="Активация", help_text="Активируйте пользователя", db_index=True)
    token = models.CharField(max_length=100, verbose_name="Токен", **NULLABLE, db_index=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        """ Строковое представление данных """
        return f'{self.last_name} {self.first_name}'

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = "Пользователи"
        # Прописываем кастомные права пользователя
        permissions =[
            ("Can_edit_is_active", "Can edit is active"),
        ]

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

