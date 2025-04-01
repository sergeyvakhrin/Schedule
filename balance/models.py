from django.db import models

from mailing.models import Lesson
from users.models import User


NULLABLE = {"null": True, "blank": True}


class Balance(models.Model):
    """ Модель для отслеживания денежного баланса школы """
    user_money_receipt = models.OneToOneField(User, verbose_name="Плательщик", on_delete=models.SET_NULL, **NULLABLE)
    user_money_spending = models.OneToOneField(User, verbose_name="Получатель", on_delete=models.SET_NULL, **NULLABLE)
    amount = models.FloatField(verbose_name="Сумма", default=0)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)
    lesson = models.OneToOneField(Lesson, verbose_name="Урок", on_delete=models.SET_NULL, **NULLABLE)
