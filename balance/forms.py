from django.forms import ModelForm
from django import forms

from balance.models import Payment
from mailing.forms import StyleMixin
from users.models import CHOICES_USER, User


class BalanceCreateForm(StyleMixin, ModelForm):
    """ Форма для создания прихода денег """
    class Meta:
        model = Payment
        exclude = ('lesson',)

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceCreateForm, self).__init__(*args, **kwargs)

        self.fields['user'].queryset = User.objects.filter(status='student').order_by('last_name')

    # TODO: Выводить в форму только Учеников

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


class BalanceUpdateForm(StyleMixin, ModelForm):
    """ Форма для обновления прихода денег """
    class Meta:
        model = Payment
        exclude = ('lesson',)

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(BalanceUpdateForm, self).__init__(*args, **kwargs)

        self.fields['user'].disabled = True
