from django.db import models


NULLABLE = {"null": True, "blank": True}


class Contact(models.Model):
    """ Модель для хранения контактов школы """
    text = models.TextField(verbose_name='Контакты организации', **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)

    def __str__(self):
        """ Строковое представление данных """
        return f'{self.text}'

    class Meta:
        verbose_name = 'Контакт'
        verbose_name_plural = "Контакты"
