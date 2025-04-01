from django.db import models

from mailing.models import Lesson
from users.models import User


NULLABLE = {"null": True, "blank": True}


class Payment(models.Model):
    """ Модель для поступления денег """
    user = models.ForeignKey(User, verbose_name="Пользователь", on_delete=models.PROTECT, **NULLABLE)
    payment = models.FloatField(verbose_name="Сумма", default=0)
    lesson = models.ForeignKey(Lesson, verbose_name="Урок", on_delete=models.PROTECT, **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    def __str__(self):
        return f'{self.user} {self.payment}'

    class Meta:
        verbose_name = "Поступление денег"
        verbose_name_plural = "Поступления денег"


class Spending(models.Model):
    """ Модель для списания денег """
    lesson = models.ForeignKey(Lesson, verbose_name='За урок', on_delete=models.PROTECT)
    user = models.ForeignKey(User, verbose_name='Пользователь', on_delete=models.PROTECT)
    spending = models.FloatField(verbose_name='Сумма списания', **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    def __str__(self):
        return f'{self.spending}'

    class Meta:
        verbose_name = "Списание денег"
        verbose_name_plural = "Списания денег"






