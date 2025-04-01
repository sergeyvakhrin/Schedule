from django.contrib import admin

from balance.models import Payment, Spending


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'user', 'lesson', 'payment']


@admin.register(Spending)
class SpendingAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'user', 'lesson', 'spending']
