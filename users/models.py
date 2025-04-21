import pytz
from IPython.core.magic_arguments import defaults
from django.contrib.auth.models import AbstractUser
from django.db import models

from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile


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
    avatar = models.ImageField(max_length=500, upload_to="users/avatars/", default="users/avatars/pic.jpg", verbose_name="Фото", **NULLABLE, db_index=True)
    date_of_birth = models.DateField(verbose_name="Дата рождения", **NULLABLE, db_index=True)
    country = models.CharField(max_length=50, verbose_name="Страна", choices=pytz.country_names.items(), **NULLABLE, db_index=True)
    status = models.CharField(max_length=20, verbose_name='Статус', choices=CHOICES_USER, default=CHOICES_USER.get('student'))  # TODO: Похоже чойс не работает так
    email_confirm = models.BooleanField(default=False, verbose_name='Получать оповещения на почту', db_index=True)
    phone_confirm = models.BooleanField(default=False, verbose_name='Получать оповещения по смс', db_index=True)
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

    # def save(self, *args, **kwargs):
    #     if self.avatar:
    #         self.avatar = resize_and_pad_image(self.avatar)
    #     super().save(*args, **kwargs)


# def resize_and_pad_image(image, target_size=(1024, 768), background_color=(0, 0, 0)):
#     # Изменяет размер изображения и заполняет пустоты белым цветом.
#     img = Image.open(image)
#     img = img.convert('RGB')
#
#     # Изменяем размер изображения с сохранением пропорций
#     img.thumbnail(target_size, Image.Resampling.LANCZOS)
#     img_io = BytesIO()
#     img.save(img_io, 'JPEG', quality=70)
#     new_image_file = ContentFile(img_io.getvalue(), name=image.name)
#     return new_image_file

