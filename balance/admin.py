from django.contrib import admin

from balance.models import Balance


@admin.register(Balance)
class BalanceAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'user', 'lesson', 'balance']

#
# @admin.register(Spending)
# class SpendingAdmin(admin.ModelAdmin):
#     """ Выводим в админ панель таблицу баланс """
#     list_display = ['id', 'user', 'lesson', 'spending']
