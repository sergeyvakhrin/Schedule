import datetime

from django.db.models import Q
from django.forms import ModelForm, TextInput, PasswordInput
from django import forms

from balance.models import Balance, ConfigSchool, Subscription, OpenShift
from balance.services import shift_validate, get_balance, get_balance_smsaero
from mailing.forms import StyleMixin
from sertificate.models import Sertificate
from users.models import CHOICES_USER, User


class BalanceCreateStudentForm(StyleMixin, ModelForm):
    """ Форма для создания прихода денег """
    class Meta:
        model = Balance
        fields = ('user', 'type_amount', 'amount', 'description')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceCreateStudentForm, self).__init__(*args, **kwargs)

        self.fields['user'].queryset = User.objects.filter(status='student').order_by('last_name')

    def clean_user(self):
        """ Вносятся деньги учащимися за обучение """
        if not shift_validate():
            raise forms.ValidationError('Смена не открыта!!!')

        cleaned_data = self.cleaned_data['user']
        if cleaned_data is None:
            raise forms.ValidationError('Укажите студента!!!')
        if cleaned_data.status != 'student':
            raise forms.ValidationError("Выберите ученика!!! Вносятся деньги учащимися за обучение.")
        return cleaned_data

    def clean_amount(self):
        """ Введенное число должно быть положительным """
        cleaned_data = self.cleaned_data['amount']
        token = self.data.getlist('sertificate')
        if token == ['']:
            token = None

        if token is None and cleaned_data <= 0:
            raise forms.ValidationError("Укажите Сумму внесения наличных или Сертификат. Сумма должна быть больше Нуля!!!")
        if token and cleaned_data > 0:
            raise forms.ValidationError('Не используйте одновременно и оплату наличными и сертификатом! Сделайте два разных прихода.')
        if token is None and cleaned_data > 0:
            return cleaned_data

        # sertificate = Sertificate.objects.filter(token=token[0]).first()
        # if sertificate:
        #     if sertificate.presentation:
        #         raise forms.ValidationError(f"Сертификат уже использован {sertificate.user} {sertificate.update_at}")
        #     if not sertificate.is_active:
        #         raise forms.ValidationError('Сертификат еще не вручался!!!')
        #     if sertificate.is_active:
        #         user = self.data.getlist('user')[0]
        #         if user:
        #             user = User.objects.filter(pk=int(user))[0]
        #             if user != sertificate.user:
        #                 raise forms.ValidationError(f'Сертификат принадлежит {sertificate.user}')
        #             cleaned_data = sertificate.summa
        #             sertificate.presentation = True
        #             sertificate.save()
        # else:
        #     raise forms.ValidationError('Сертификат не найден!!!')
        return cleaned_data


class BalanceCreateStaffForm(StyleMixin, ModelForm):
    """ Форма для создания прихода денег """
    class Meta:
        model = Balance
        fields = ('user', 'type_amount', 'amount', 'description')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceCreateStaffForm, self).__init__(*args, **kwargs)

        self.fields['user'].queryset = User.objects.filter(status__in=['student', 'staff', 'moderator', 'director']).exclude(is_superuser=True).order_by('last_name')

    def clean_user(self):
        """ Вносятся деньги работникам """
        if not shift_validate():
            raise forms.ValidationError('Смена не открыта!!!')

        cleaned_data = self.cleaned_data['user']
        # if cleaned_data.status == 'student':
        #     raise forms.ValidationError("Выберите преподавателя или администратора!!! Выплачиваются деньги работникам.")
        return cleaned_data

    def clean_amount(self):
        """ Введенное число должно быть положительным. Делаем введенное число отрицательным для записи в базу. """
        cleaned_data = self.cleaned_data['amount']
        if cleaned_data <= 0:
            raise forms.ValidationError("Сумма должна быть больше Нуля!!!")
        return -cleaned_data


class BalanceUpdateForm(StyleMixin, ModelForm):
    """ Форма для обновления прихода денег """
    class Meta:
        model = Balance
        fields = ('user', 'type_amount', 'amount', 'lesson', 'date_lesson', 'time_lesson', 'description')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceUpdateForm, self).__init__(*args, **kwargs)

        amount = kwargs.get('instance').amount
        user = kwargs.get('instance').user
        subscription = kwargs.get('instance').subscription
        lesson = kwargs.get('instance').lesson

        self.fields['user'].disabled = True
        self.fields['amount'].disabled = True
        self.fields['type_amount'].disabled = True
        if lesson:
            self.fields['type_amount'].widget = forms.HiddenInput()
        if subscription:
            self.fields['type_amount'].choices = {subscription: subscription}
        if lesson is None:
            self.fields['lesson'].widget = forms.HiddenInput()

        if user.status == 'student':
            if amount <= 0.0:
                self.fields['amount'].disabled = True
                self.fields['type_amount'].disabled = True
                self.fields['lesson'].disabled = True
                self.fields['date_lesson'].disabled = True
                self.fields['time_lesson'].disabled = True
            else:
                self.fields['lesson'].widget = forms.HiddenInput()
                self.fields['date_lesson'].widget = forms.HiddenInput()
                self.fields['time_lesson'].widget = forms.HiddenInput()
        else:
            if amount >= 0.0:
                self.fields['amount'].disabled = True
                self.fields['type_amount'].disabled = True
                self.fields['lesson'].disabled = True
                self.fields['date_lesson'].disabled = True
                self.fields['time_lesson'].disabled = True
            else:
                self.fields['lesson'].widget = forms.HiddenInput()
                self.fields['date_lesson'].widget = forms.HiddenInput()
                self.fields['time_lesson'].widget = forms.HiddenInput()


class ConfigSchoolUpdateForm(StyleMixin, ModelForm):
    """ Форма для обновления настроек """
    class Meta:
        model = ConfigSchool
        # fields = ['name', 'inn', 'ogrn', 'rs', 'bik', 'bank', 'ks', 'address', 'director', 'buhgalter', 'okved', 'phone', 'description', 'period_day', 'period_week', 'period_month']
        exclude = ('sertificate_reneration', )
        # widgets = {
        #     "telegram_bot_token": PasswordInput(attrs={'placeholder':'******************************************************','autocomplete': 'off','data-toggle': 'password'}),
        #     "password": PasswordInput(attrs={'placeholder':'******************************************************','autocomplete': 'off','data-toggle': 'password'}),
        #     "smsaero_api_key": PasswordInput(attrs={'placeholder':'******************************************************','autocomplete': 'off','data-toggle': 'password'}),
        # }

    time_sms = forms.TimeField(widget=forms.TextInput(attrs={
        'class': 'timepicker',
        'type': 'time',
    }), label='')



    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(ConfigSchoolUpdateForm, self).__init__(*args, **kwargs)

        self.fields['balance_smsaero'].disabled = True
        self.fields['last_send_sms'].disabled = True

        # password = kwargs.get('instance').password
        # telegram_bot_token = kwargs.get('instance').telegram_bot_token
        # smsaero_api_key = kwargs.get('instance').smsaero_api_key


class SubscriptionCreateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Subscription
        fields = ('discipline', 'staff', 'student', 'quantity_visits', 'price', 'type_amount', 'description', 'count_visits', 'is_active', 'date_bay')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SubscriptionCreateForm, self).__init__(*args, **kwargs)

        self.fields['count_visits'].widget = forms.HiddenInput()
        self.fields['is_active'].widget = forms.HiddenInput()
        self.fields['date_bay'].initial = datetime.datetime.now().date()
        self.fields['date_bay'].widget = forms.HiddenInput()


class SubscriptionUpdateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Subscription
        fields = ['discipline', 'staff', 'student', 'quantity_visits', 'price', 'type_amount', 'count_visits', 'date_bay', 'description', 'is_active']

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SubscriptionUpdateForm, self).__init__(*args, **kwargs)

        auth_user = self.request.user

        self.fields['count_visits'].disabled = True
        self.fields['is_active'].widget = forms.HiddenInput()
        self.fields['date_bay'].disabled = True

        # if self.instance.count_visits != 0: # TODO: идея была в том, что если еще не было посещений по абонементу, то можно внести в абонемент изменение
                                            # TODO: но у заказчика вышла ошибка при update и я не смог разобраться в чем причина. Потому убираю это условие.
        self.fields['discipline'].disabled = True
        self.fields['staff'].disabled = True
        self.fields['student'].disabled = True
        self.fields['quantity_visits'].disabled = True
        self.fields['price'].disabled = True
        self.fields['type_amount'].disabled = True


        if not auth_user.has_perm('balance.delete_subscription'):
            self.fields['is_active'].disabled = True


class OpenShiftOpenCreateForm(StyleMixin, ModelForm):
    """ Форма для создания события открытия/закрытия смены """
    class Meta:
        model = OpenShift
        fields = ['status', 'date_shift', 'time_shift', 'user', 'description']

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(OpenShiftOpenCreateForm, self).__init__(*args, **kwargs)

        auth_user = self.request.user

        self.fields['status'].initial = True
        self.fields['status'].widget = forms.HiddenInput()
        self.fields['user'].initial = auth_user
        self.fields['user'].disabled = True
        self.fields['date_shift'].initial = datetime.datetime.now().date()
        self.fields['date_shift'].disabled = True
        self.fields['time_shift'].initial = datetime.datetime.now().time()
        self.fields['time_shift'].disabled = True
        if auth_user.is_superuser:
            self.fields['user'].disabled = False

    def clean_status(self):
        cleaned_data = self.cleaned_data['status']
        shifts = OpenShift.objects.all().order_by('-id')
        if shifts:
            if shifts.first().status:
                raise forms.ValidationError(f"Смена уже открыта {self.request.user}!")
        return cleaned_data


class OpenShiftCloseCreateForm(StyleMixin, ModelForm):
    """ Форма для создания события открытия/закрытия смены """
    class Meta:
        model = OpenShift
        fields = ['status', 'date_shift', 'time_shift', 'user', 'description']

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(OpenShiftCloseCreateForm, self).__init__(*args, **kwargs)

        auth_user = self.request.user

        self.fields['status'].initial = False
        self.fields['status'].widget = forms.HiddenInput()
        self.fields['user'].initial = auth_user
        self.fields['user'].disabled = True
        self.fields['date_shift'].initial = datetime.datetime.now().date()
        self.fields['date_shift'].disabled = True
        self.fields['time_shift'].initial = datetime.datetime.now().time()
        self.fields['time_shift'].disabled = True
        if auth_user.is_superuser:
            self.fields['user'].disabled = False

    # def clean_status(self):
    #     cleaned_data = self.cleaned_data['status']
    #     shifts = OpenShift.objects.all().order_by('-id')
    #     if shifts:
    #         if not shifts.first().status:
    #             raise forms.ValidationError(f"Смена уже закрыта!")
    #     return cleaned_data
