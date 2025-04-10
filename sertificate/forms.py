from mailing.forms import StyleMixin
from django.forms import ModelForm
import secrets

from sertificate.models import Sertificate


class SertificateForm(StyleMixin, ModelForm):
    """ Форма для ручного добавления сертификатов """
    class Meta:
        model = Sertificate
        exclude = ('validity_period', )

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(SertificateForm, self).__init__(*args, **kwargs)


class SertificateGenerationForm(StyleMixin, ModelForm):
    """ Форма для автоматического создания сертификатов """
    class Meta:
        model = Sertificate
        exclude = ('validity_period', 'token', 'is_active', 'presentation')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(SertificateGenerationForm, self).__init__(*args, **kwargs)



