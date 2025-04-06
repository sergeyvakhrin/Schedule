from django.contrib import admin

from balance.models import Balance


@admin.register(Balance)
class BalanceAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу баланс """
    list_display = ['id', 'date_lesson', 'time_lesson', 'user', 'lesson', 'amount']
    list_filter = ('user',)
    list_per_page = 20
    actions = ['del_all_balance']

    @admin.action(description='Удалить весь баланс')
    def del_all_balance(self, request, queryset):
        """ Логика дополнительного действия """
        count = Balance.objects.all().delete()
        self.message_user(request, f'Изменено {count} записей')

