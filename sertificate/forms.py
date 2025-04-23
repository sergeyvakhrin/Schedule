from mailing.forms import StyleMixin
from django.forms import ModelForm
from django import forms

from sertificate.models import Sertificate, Subscription
from users.models import User


class SertificateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Sertificate
        exclude = ('validity_period', )

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SertificateForm, self).__init__(*args, **kwargs)

        self.fields['token'].widget = forms.HiddenInput()

        auth_user = self.request.user
        user = self.instance.user
        if user:
            self.fields['user'].disabled = True
            self.fields['summa'].disabled = True
        else:
            self.fields['presentation'].widget = forms.HiddenInput()

        self.fields['user'].queryset = User.objects.filter(status='student')
        self.fields['is_active'].disabled = True
        self.fields['presentation'].disabled = True

        if auth_user.has_perm('sertificate.can_edit_is_active'):
            self.fields['is_active'].disabled = False
            self.fields['summa'].disabled = False
        if auth_user.has_perm('sertificate.can_edit_presentation'):
            self.fields['presentation'].disabled = False
            self.fields['summa'].disabled = False
        if auth_user.has_perm('sertificate.can_edit_user'):
            self.fields['user'].disabled = False
            self.fields['summa'].disabled = False


class SertificateCreateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Sertificate
        exclude = ('validity_period', 'user')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(SertificateCreateForm, self).__init__(*args, **kwargs)

        self.fields['presentation'].widget = forms.HiddenInput()
        self.fields['is_active'].widget = forms.HiddenInput()


class SertificateGenerationForm(StyleMixin, ModelForm):
    """ Форма для автоматического создания сертификатов """
    class Meta:
        model = Sertificate
        exclude = ('validity_period', 'token', 'is_active', 'presentation', 'user')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(SertificateGenerationForm, self).__init__(*args, **kwargs)


class SubscriptionCreateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Subscription
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SubscriptionCreateForm, self).__init__(*args, **kwargs)

        self.fields['count_visits'].widget = forms.HiddenInput()
        self.fields['is_active'].widget = forms.HiddenInput()


class SubscriptionUpdateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Subscription
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SubscriptionUpdateForm, self).__init__(*args, **kwargs)

        auth_user = self.request.user

        self.fields['count_visits'].disabled = True

        if not auth_user.has_perm('sertificate.delete_subscription'):
            self.fields['is_active'].disabled = True






