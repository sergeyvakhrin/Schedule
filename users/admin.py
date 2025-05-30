import secrets

from django.contrib import admin

from users.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """ Выводим в админ панель таблицу пользователей """
    list_display = ['id', 'email', 'last_name', 'first_name', 'status', 'tg_id', 'debt', 'cash_balance', 'is_active', 'email_confirm', 'phone_confirm', 'tg_confirm', 'last_login']
    actions = ['set_debt_zero']
    list_filter = ('email',)
    list_per_page = 20
    search_fields = ('last_name', 'first_name', 'email')

    def save_model(self, request, obj, form, change):
        """
        Действия при изменении данных пользователя в админке:
        - Хэшируем пароль
        - Задаем токен для подтверждения регистрации
        - TODO при смене почты, отправлять на новую почту подтверждение почты и только после подтверждения менять данные почты
        """
        if "password" in form.changed_data:
            obj.set_password(obj.password)
        token = secrets.token_hex(16)
        obj.token = token
        super().save_model(request, obj, form, change)

    # def delete_queryset(self, request, queryset):  # TODO: Включить
    #     """ Делаем не активным при попытке удаления """
    #     queryset.update(is_active=False)


    @admin.action(description='Обнулить ВСЕ задолженность')
    def set_debt_zero(self, request, queryset):
        """ Логика дополнительного действия """
        count = User.objects.update(cash_balance=0, debt=0)
        self.message_user(request, f'Изменено {count} записей')
