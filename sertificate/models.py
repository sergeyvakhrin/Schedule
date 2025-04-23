from django.db import models

from mailing.models import Discipline, StaffPerson, Student
from users.models import User

NULLABLE = {"null": True, "blank": True}

CHOICES_SUMM = {
        1000: 1000,
        2000: 2000,
        3000: 3000,
        5000: 5000,
        10000: 10000,
    }

QUANTITY_VISITS = {
    5: 5,
    10: 10
}


class Sertificate(models.Model):
    """ Модель для поступления денег """
    name = models.CharField(max_length=50, verbose_name='Наименование', default="Сертификат", db_index=True)
    image = models.ImageField(max_length=500, upload_to="sertificate/", default="users/avatars/pic.jpg", verbose_name="Фото", **NULLABLE, db_index=True)
    description = models.TextField(verbose_name='Описание', default='Сертификат является именным. Его может предъявить на оплату только тот, на кого зарегистрирован данный сертификат.', db_index=True)
    token = models.CharField(max_length=50, verbose_name='Токен сертификата', db_index=True)
    summa = models.IntegerField(verbose_name='Сумма сертификата', choices=CHOICES_SUMM, default=1000, db_index=True)
    validity_period = models.DurationField(verbose_name='Срок действия сертификата', **NULLABLE, db_index=True)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True, db_index=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True, db_index=True)
    is_active = models.BooleanField(default=False, verbose_name='Сертификат вручен', db_index=True)
    presentation = models.BooleanField(default=False, verbose_name='Сертификат использован', db_index=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, verbose_name='Пользователь', **NULLABLE, db_index=True)

    # TODO: Как доп заработок можно предложить расширить модель "на что действует сертификат"

    def __str__(self):
        return f'{self.name} {self.summa}'

    class Meta:
        verbose_name = "Сертификат"
        verbose_name_plural = "Сертификаты"
        permissions = [
            ('can_edit_is_active', 'can edit is_active'),
            ('can_edit_presentation', 'can edit presentation'),
            ('can_edit_user', 'can edit user'),
        ]

    # def save(self, *args, **kwargs):
    #     if self.image:
    #         self.image = resize_and_pad_image(self.image)
    #     super().save(*args, **kwargs)


class Subscription(models.Model):
    """ Модель абонементов на посещение """
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE, verbose_name='Дисциплина')
    staff = models.ForeignKey(StaffPerson, on_delete=models.CASCADE, verbose_name='Преподаватель')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, verbose_name='Ученик')
    quantity_visits = models.PositiveIntegerField(verbose_name='На сколько посещений', choices=QUANTITY_VISITS, default=5)
    price = models.PositiveIntegerField(verbose_name='Стоимость абонемента') # TODO: Добавить проверку, что бы не было значения Ноль
    count_visits = models.PositiveIntegerField(verbose_name='Использовано посещений', default=0)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True, db_index=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True, db_index=True)
    is_active = models.BooleanField(default=False, verbose_name='Абонемент израсходован')

    def __str__(self):
        return f'{self.user.name} {self.discipline.name} {self.staff.name}'

    class Meta:
        verbose_name = "Абонемент"
        verbose_name_plural = "Абонементы"





