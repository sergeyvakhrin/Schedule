from django.contrib import admin

from sertificate.models import Sertificate, Subscription


# @admin.register(Sertificate)
# class SertificateAdmin(admin.ModelAdmin):
#     """ Выводим в админ панель таблицу баланс """
#     list_display = ['id', 'user', 'name', 'token', 'summa', 'validity_period', 'created_at', 'update_at', 'is_active', 'presentation']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'discipline', 'staff', 'student', 'quantity_visits', 'price', 'count_visits', 'created_at', 'update_at', 'is_active']


