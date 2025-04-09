from django.forms import ModelForm
from django import forms

from balance.models import Balance, ConfigSchool
from mailing.forms import StyleMixin
from users.models import CHOICES_USER, User


class BalanceCreateStudentForm(StyleMixin, ModelForm):
    """ Форма для создания прихода денег """
    class Meta:
        model = Balance
        fields = ('user', 'amount', 'description')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceCreateStudentForm, self).__init__(*args, **kwargs)

        self.fields['user'].queryset = User.objects.filter(status='student').order_by('last_name')

    def clean_user(self):
        """ Вносятся деньги учащимися за обучение """
        cleaned_data = self.cleaned_data['user']
        if cleaned_data.status != 'student':
            raise forms.ValidationError("Выберите ученика!!! Вносятся деньги учащимися за обучение.")
        return cleaned_data

    def clean_amount(self):
        """ Введенное число должно быть положительным """
        cleaned_data = self.cleaned_data['amount']
        if cleaned_data <= 0:
            raise forms.ValidationError("Сумма должна быть больше Нуля!!!")
        return cleaned_data


class BalanceCreateStaffForm(StyleMixin, ModelForm):
    """ Форма для создания прихода денег """
    class Meta:
        model = Balance
        fields = ('user', 'amount', 'description')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceCreateStaffForm, self).__init__(*args, **kwargs)

        self.fields['user'].queryset = User.objects.filter(status__in=['staff', 'moderator']).order_by('last_name')

    def clean_user(self):
        """ Вносятся деньги работникам """
        cleaned_data = self.cleaned_data['user']
        if cleaned_data.status == 'student':
            raise forms.ValidationError("Выберите преподавателя или администратора!!! Выплачиваются деньги работникам.")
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
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceUpdateForm, self).__init__(*args, **kwargs)

        self.fields['user'].disabled = True
        amount = kwargs.get('instance').amount
        user = kwargs.get('instance').user
        if user.status == 'student':
            if amount <= 0.0:
                self.fields['amount'].disabled = True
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
        fields = '__all__'
