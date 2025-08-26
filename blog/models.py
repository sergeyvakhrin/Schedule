from django.db import models

from mailing.models import NULLABLE
from users.models import User

from PIL import Image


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
        # Сначала сохраняем объект, чтобы получить файл avatar
        super().save(*args, **kwargs)

        if self.image:
            img = Image.open(self.image.path)

            # Пример сжатия: изменяем размер, если изображение слишком большое
            max_size = (800, 800)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)

            # Перезаписываем файл сжатым изображением
            img.save(self.image.path, optimize=True, quality=70)  # качество 70% для сжатия
