from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AuthenticationForm
from django.core.mail import send_mail
from django.forms import ModelForm
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.safestring import mark_safe
import smtplib
import secrets

from balance.services import get_balance
from mailing.forms import StyleMixin
from mailing.models import Student
from mailing.services import get_date_time_for_form_create

from users.models import User, CHOICES_USER, CHOICES_STAFF
from users.services import create_users, change_group
from users.tasks import send_mail_userregisterform


class MyAuthenticationForm(StyleMixin, AuthenticationForm):
    """ Добавляем миксин стилей """

    def clean(self):
        # Приводим логин к нижнему регистру
        username = self.cleaned_data.get('username')
        if username:
            self.cleaned_data['username'] = username.lower()
        return super().clean()


class UserRegisterForm(StyleMixin, UserCreationForm):

    class Meta:
        model = User
        fields = ('email', 'avatar', 'first_name', 'last_name', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(UserRegisterForm, self).__init__(*args, **kwargs)

        # self.fields['date_of_birth'] = forms.DateField(widget=forms.TextInput(attrs={
        #     'class': 'datepicker form-control',
        #     'type': 'date',
        # }),
        #     initial=self.fields['date_of_birth'],
        #     label='Дата рождения',
        # )

    def clean_email(self):
        """ Проверяем почту на существование. """
        cleaned_data = self.cleaned_data['email']
        user = User.objects.filter(email=cleaned_data).first()
        if user:
            raise ValidationError(f'Пользователь с такой почтой уже существует!!!')

                               # TODO: ВКЛЮЧИТЬ В БОЕВОМ РЕЖИМЕ!!!!

        server_response = send_mail_userregisterform.delay(cleaned_data)

        if server_response:
            return cleaned_data
        else:
            raise ValidationError(f"Что-то пошло не так! Вероятно почта {cleaned_data} не существует! Попробуйте еще раз.")

        return cleaned_data

    def clean_phone(self):
        """ Проверка корректности телефона """
        cleaned_data = self.cleaned_data['phone']

        if cleaned_data:
            allowed_characters = '+-() 0123456789' # TODO: сделать отдельный метод validation_phone. Добавить проверку кол-ва цифр в номере.
            for item in cleaned_data:
                if item not in allowed_characters:
                    raise ValidationError(f'{item} - Не допустимый символ в номере телефона!!!')

        return cleaned_data


class UserCreateForm(StyleMixin, UserCreationForm):
    """ Форма для создания пользователя вручную. """
    class Meta:
        model = User
        fields = ('avatar', 'status', 'first_name', 'last_name', 'email', 'phone')

    # TODO: Добавить валидацию полей 'email', 'phone', 'tg_name'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(UserCreateForm, self).__init__(*args, **kwargs)

        if list(self.request.GET.keys()):
            date_time_slot = list(self.request.GET.keys())[0]
            self.date_slot, self.time_slot, self.discipline, self.description, self.staffPerson, self.audience, self.student, self.groupstudents, self.price, self.is_active = get_date_time_for_form_create(date_time_slot)
            self.staffPerson = None if self.staffPerson == "None" else self.staffPerson
            self.student = None if self.student == "None" else self.student


        # self.fields['date_of_birth'] = forms.DateField(widget=forms.TextInput(attrs={
        #     'class': 'datepicker form-control',
        #     'type': 'date',
        # }),
        #     initial=self.fields['date_of_birth'],
        #     label='Дата рождения',
        # )
        
        if self.staffPerson == 'staffPerson':
            self.fields['status'].initial = 'staff'
            self.fields['status'].choices = CHOICES_STAFF
        if self.student == 'student':
            self.fields['status'].initial = 'student'
            self.fields['status'].disabled = True


    def clean_email(self):
        """ Проверяем почту на существование. """
        cleaned_data = self.cleaned_data['email']
        user = User.objects.filter(email=cleaned_data).first()
        if user:
            raise ValidationError(f'Пользователь с такой почтой уже существует!!!')

                               # TODO: ВКЛЮЧИТЬ В БОЕВОМ РЕЖИМЕ!!!!

        server_response = send_mail_userregisterform.delay(cleaned_data)

        if server_response:
            return cleaned_data
        else:
            raise ValidationError(f"Что-то пошло не так! Вероятно почта {cleaned_data} не существует! Попробуйте еще раз.")

        return cleaned_data

    def clean_phone(self):
        """ Проверка корректности телефона """
        cleaned_data = self.cleaned_data['phone']

        if cleaned_data:
            allowed_characters = '+-() 0123456789'
            for item in cleaned_data:
                if item not in allowed_characters:
                    raise forms.ValidationError(f'{item} - Не допустимый символ в номере телефона!!!')

        return cleaned_data


# class UserForm(StyleMixin, ModelForm):
#     class Meta:
#         model = User
#         fields = '__all__'


class UserManagerForm(StyleMixin, ModelForm):
    """ Прописываем форму для кастомных прав доступа """
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'phone', 'avatar', 'is_active')

    def __init__(self, *args, **kwargs):
        """ Что бы скрыть в форме "Пароль не задан" """
        self.request = kwargs.pop('request')
        super().__init__(*args, **kwargs)

    def clean_phone(self):
        """ Проверка корректности телефона """
        cleaned_data = self.cleaned_data['phone']

        allowed_characters = '+-() 0123456789'
        for item in cleaned_data:
            if item not in allowed_characters:
                cleaned_data = cleaned_data.replace(item, '')

        return cleaned_data


class UserProfileForm(StyleMixin, UserChangeForm):
    """ Форма для отображения профиля пользователя. """
    class Meta:
        model = User
        fields = ('avatar', 'status', 'first_name', 'last_name','email', 'phone', 'tg_name', 'tg_id', 'date_of_birth', 'country', 'phone_confirm', 'email_confirm', 'tg_confirm', 'debt', 'cash_balance', 'is_active')

    date_of_birth = forms.DateField(widget=forms.TextInput(attrs={
        'class': 'datepicker',
        'type': 'date',
    }), label='Дата рождения')

    def __init__(self, *args, **kwargs):
        """ Что бы скрыть в форме "Пароль не задан" """
        self.request = kwargs.pop('request')
        super().__init__(*args, **kwargs)

        auth_user = self.request.user
        user = self.instance

        get_balance(user)

        self.fields['debt'].disabled = True
        self.fields['cash_balance'].disabled = True
        self.fields['password'].widget = forms.HiddenInput()
        self.fields['phone_confirm'].widget = forms.HiddenInput()
        # if user.tg_id != None: # Уберем это, так как если один раз не верно ввел, то уже не поправишь
        #     self.fields['tg_id'].disabled = True

        # if auth_user.status != 'director':
        #     self.fields['status'].disabled = True
        #     self.fields['is_active'].widget = forms.HiddenInput()

        if auth_user != user: # Это пока уберем, так как заказчик сам создает новых пользователей и заполняет данные
            self.fields['tg_id'].widget = forms.HiddenInput()

        if auth_user.has_perm('users.Can_edit_is_active'):
            self.fields['status'].disabled = False
        else:
            self.fields['status'].disabled = True
            self.fields['is_active'].widget = forms.HiddenInput()


        if user == auth_user:
            self.fields['is_active'].widget = forms.HiddenInput()
            self.fields['status'].disabled = True

        if user.status == 'student':
            self.fields['status'].disabled = True
        else:
            self.fields['status'].choices = CHOICES_STAFF


    # TODO: Реализовать clean_ методы для полей 'email', 'phone', 'tg_name', 'email_confirm', 'phone_confirm', 'tg_confirm'. В случае изменения поля, запускать процедуру подтверждения почты, телефона или телеграм ника

    def clean_status(self):
        """ Если меняется статус, меняем группу """
        cleaned_data = self.cleaned_data['status']
        user = self.instance

        change_group(user, cleaned_data)

        return cleaned_data

    def clean_tg_confirm(self):
        """ Контроль установки флажка получения сообщений на Телеграм """
        cleaned_data = self.cleaned_data['tg_confirm']
        tg_id = self.cleaned_data['tg_id']
        user = self.instance
        if cleaned_data and user.tg_id is None and tg_id is None:
            raise ValidationError('Нельзя получать сообщения на Телеграм, если не заполнено поле Телеграм ID. Заполните это поле, воспользовавшись ботом @getmy_idbot.')

        return cleaned_data

    def clean_phone(self):
        """ Проверка корректности телефона """
        cleaned_data = self.cleaned_data['phone']

        if cleaned_data:
            allowed_characters = '+-() 0123456789'
            for item in cleaned_data:
                if item not in allowed_characters:
                    cleaned_data = cleaned_data.replace(item, '')

        return cleaned_data