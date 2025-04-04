from django.db import models

from mailing.models import Lesson
from users.models import User


NULLABLE = {"null": True, "blank": True}


class Balance(models.Model):
    """ Модель для поступления денег """
    user = models.ForeignKey(User, verbose_name="Пользователь", on_delete=models.PROTECT, **NULLABLE)
    amount = models.FloatField(verbose_name="Сумма", default=0)
    lesson = models.ForeignKey(Lesson, verbose_name="Урок", on_delete=models.CASCADE, **NULLABLE)
    date_lesson = models.DateField(verbose_name="Дата урока", **NULLABLE)
    time_lesson = models.TimeField(verbose_name="Время урока", **NULLABLE)
    description = models.TextField(verbose_name="Описание", default='Описание', **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    def __str__(self):
        return f'{self.user} {self.amount}'

    class Meta:
        verbose_name = "Баланс"
        verbose_name_plural = "Балансы"
        ordering = ['-date_lesson', '-time_lesson']



