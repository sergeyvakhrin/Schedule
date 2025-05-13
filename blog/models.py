from django.db import models

from mailing.models import NULLABLE, resize_and_pad_image
from users.models import User


class Blog(models.Model):
    """ Класс для модели Попытки """
    title = models.CharField(max_length=100, verbose_name="Заголовок", default='Заголовок', **NULLABLE, db_index=True)
    post = models.TextField(verbose_name="Статья", default='Тут должен быть текст новой статьи', db_index=True)
    image = models.ImageField(max_length=500, upload_to="blog", verbose_name="Фото", **NULLABLE, db_index=True)
    views_count = models.PositiveIntegerField(default=0, verbose_name="Количество просмотров", db_index=True)
    created_at = models.DateTimeField(verbose_name="Дата создания", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(verbose_name="Дата изменения рассылки", auto_now=True, db_index=True)
    is_published = models.BooleanField(default=True, verbose_name="Опубликовано", db_index=True)
    owner = models.ForeignKey(User, **NULLABLE, verbose_name='Владелец', on_delete=models.SET_NULL, db_index=True)

    def __str__(self):
        """ Строковое представление данных """
        return f"{self.title}"

    class Meta:
        verbose_name = "Статья"
        verbose_name_plural = "Статьи"
        ordering = ("title",)

    def save(self, *args, **kwargs):
        if self.image:
            self.image = resize_and_pad_image(self.image)
        super().save(*args, **kwargs)
