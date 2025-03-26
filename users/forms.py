from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AuthenticationForm
from django.core.mail import send_mail
from django.forms import ModelForm
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.safestring import mark_safe
import smtplib

from config.settings import EMAIL_HOST_USER
from mailing.forms import StyleMixin
from mailing.models import Student
from users.models import User


class MyAuthenticationForm(StyleMixin, AuthenticationForm):
    """ Добавляем миксин стилей """


class UserRegisterForm(StyleMixin, UserCreationForm):

    class Meta:
        model = User
        fields = ('email', 'avatar', 'first_name', 'last_name', 'date_of_birth', 'phone', 'tg_name', 'country', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(UserRegisterForm, self).__init__(*args, **kwargs)

        self.fields['date_of_birth'] = forms.DateField(widget=forms.TextInput(attrs={
            'class': 'datepicker form-control',
            'type': 'date',
        }),
            initial=self.fields['date_of_birth'],
            label='Дата рождения',
        )

    def clean_email(self):
        """ Проверяем почту на существование. """
        cleaned_data = self.cleaned_data['email']
        if self.cleaned_data['email'] is None:
            raise forms.ValidationError("Введите Вашу почту!")
        try:
            server_response = send_mail(
                subject="Регистрация в он-лайн сервисе школы вокала!!!",
                message=f"Поздравляем!\nВы зарегистрировались в он-лайн сервисе школы вокала!\n"
                        f"Теперь Вы можете пользоваться он-лайн расписанием и планировать свое время.\n"
                        f"Не забудьте в личном кабинете заполнить номер телефона и телеграм ник, для получения "
                        f"информации об обновлениях в расписании и новостях школы.",
                from_email=EMAIL_HOST_USER,
                recipient_list=[cleaned_data]
            )
            return cleaned_data
        except smtplib.SMTPException as server_response:
            raise forms.ValidationError("Такой почты не существует! Проверьте корректность введенной почты.")


class UserCreateForm(StyleMixin, UserCreationForm):
    """ Форма для создания пользователя вручную. """
    class Meta:
        model = User
        fields = ('avatar', 'status', 'first_name', 'last_name', 'date_of_birth', 'email', 'phone', 'tg_name', 'country')

    # TODO: Добавить валидацию полей 'email', 'phone', 'tg_name'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(UserCreateForm, self).__init__(*args, **kwargs)

        self.fields['date_of_birth'] = forms.DateField(widget=forms.TextInput(attrs={
            'class': 'datepicker form-control',
            'type': 'date',
        }),
            initial=self.fields['date_of_birth'],
            label='Дата рождения',
        )

# class UserForm(StyleMixin, ModelForm):
#     class Meta:
#         model = User
#         fields = '__all__'


class UserManagerForm(StyleMixin, ModelForm):
    """ Прописываем форму для кастомных прав доступа """
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'phone', 'avatar', 'is_active')


class UserProfileForm(StyleMixin, UserChangeForm):
    """ Форма для отображения профиля пользователя. """
    class Meta:
        model = User
        fields = ('avatar', 'first_name', 'last_name','email', 'phone', 'tg_name', 'date_of_birth', 'country', 'cash_balance')

    date_of_birth = forms.DateField(widget=forms.TextInput(attrs={
        'class': 'datepicker',
        'type': 'date',
    }), label='Дата рождения')

    def __init__(self, *args, **kwargs):
        """ Что бы скрыть в форме "Пароль не задан" """
        super().__init__(*args, **kwargs)

        self.fields['cash_balance'].disabled = True
        self.fields['password'].widget = forms.HiddenInput()
        # user = kwargs['instance']

    # TODO: Реализовать clean_ методы для полей 'email', 'phone', 'tg_name', 'email_confirm', 'phone_confirm', 'tg_confirm'. В случае изменения поля, запускать процедуру подтверждения почты, телефона или телеграм ника


