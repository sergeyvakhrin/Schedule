from django.contrib.auth.models import AbstractUser
from django.db import models

NULLABLE = {"null": True, "blank": True}


class User(AbstractUser):
    """ Класс для модели пользователей """
    username = None

    email = models.EmailField(unique=True, verbose_name="Почта", help_text="Для подтверждения почтового ящика Вам будет отправлено письмо со ссылкой для подтверждения.")
    email_confirm = models.BooleanField(default=False, verbose_name='Проверка почты')
    phone_confirm = models.BooleanField(default=False, verbose_name='Проверка телефона')
    tg_confirm = models.BooleanField(default=False, verbose_name='Проверка телеграм')

    avatar = models.ImageField(upload_to="users/avatars/", default="users/avatars/pic.jpg", verbose_name="Фото", **NULLABLE)
    phone = models.CharField(max_length=35, verbose_name="Телефон", **NULLABLE)
    tg_name = models.CharField(max_length=20, verbose_name='Имя в Телеграм @', **NULLABLE)
    date_of_birth = models.DateField(verbose_name="Дата рождения", **NULLABLE)
    country = models.CharField(max_length=50, verbose_name="Страна", help_text="Введите страну", **NULLABLE)
    # TODO: добавить статусы (студент, учитель) и автоматическое создание Студента или Работника
    token = models.CharField(max_length=100, verbose_name="Токен", **NULLABLE)

    is_active = models.BooleanField(default=True, verbose_name="Активация", help_text="Активируйте пользователя")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        """ Строковое представление данных """
        return f'{self.email}'

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = "Пользователи"
        # Прописываем кастомные права пользователя
        permissions =[
            ("Can_edit_is_active", "Can edit is active"),
        ]

