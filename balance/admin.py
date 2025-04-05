from django.contrib import admin

from balance.models import Balance


@admin.register(Balance)
class BalanceAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'date_lesson', 'time_lesson', 'user', 'lesson', 'amount']
    list_filter = ('user',)
    list_per_page = 20
