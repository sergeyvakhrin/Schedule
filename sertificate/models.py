from django.db import models

NULLABLE = {"null": True, "blank": True}

CHOICES_SUMM = {
        1000: 1000,
        2000: 2000,
        3000: 3000,
        5000: 5000,
        10000: 10000,
    }


class Sertificate(models.Model):
    """ Модель для поступления денег """
    name = models.CharField(max_length=50, verbose_name='Наименование', default="Сертификат")
    image = models.ImageField(upload_to="sertificate/image/", default="users/avatars/pic.jpg", verbose_name="Фото", **NULLABLE)
    description = models.TextField(verbose_name='Описание', default='Описание')
    token = models.CharField(max_length=50, verbose_name='Токен сертификата')
    summa = models.IntegerField(verbose_name='Сумма сертификата', choices=CHOICES_SUMM, default=1000)
    validity_period = models.DurationField(verbose_name='Срок действия сертификата', **NULLABLE)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True)
    update_at = models.DateTimeField(verbose_name="Дата изменения", auto_now=True)
    is_active = models.BooleanField(default=True, verbose_name='Сертификат действителен')
    presentation = models.BooleanField(default=False, verbose_name='Сертификат использован')

    # TODO: Как доп заработок можно предложить расширить модель "на что действует сертификат"

    def __str__(self):
        return f'{self.name} {self.summa}'

    class Meta:
        verbose_name = "Сертификат"
        verbose_name_plural = "Сертификаты"

