from django.contrib import admin

from balance.models import Balance, ConfigSchool, Subscription, OpenShift, BalanceSave, CashRegister
from balance.services import add_admixture


@admin.register(Balance)
class BalanceAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'date_lesson', 'time_lesson', 'user', 'lesson', 'amount', 'subscription', 'type_amount']
    list_filter = ('user',)
    list_per_page = 20
    actions = ['del_all_balance']

    @admin.action(description='Удалить весь баланс')
    def del_all_balance(self, request, queryset):
        """ Логика дополнительного действия """
        count = Balance.objects.all().delete()
        self.message_user(request, f'Изменено {count} записей')


@admin.register(ConfigSchool)
class ConfigSchoolAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'inn', 'ogrn', 'rs', 'bik', 'bank', 'ks', 'address', 'director', 'buhgalter', 'okved', 'phone', 'description', "smtp_server", "port", "default_sender"]

    def save_model(self, request, obj, form, change):
        """ Добавляем примесь в приватные данные """
        if "password" in form.changed_data:
            add_admixture(obj)

        super().save_model(request, obj, form, change)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'discipline', 'staff', 'student', 'quantity_visits', 'price', 'count_visits', 'created_at', 'update_at', 'is_active']



@admin.register(OpenShift)
class OpenShiftAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'status', 'date_shift', 'time_shift', 'user', 'description']


@admin.register(BalanceSave)
class BalanceSaveAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'date_data', 'time_data', 'event', 'user', 'type_event', 'amount']


@admin.register(CashRegister)
class CashRegisterAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'date_lesson', 'time_lesson', 'event', 'user', 'type_amount', 'amount']
