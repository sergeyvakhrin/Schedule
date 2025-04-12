from django.forms import ModelForm

from contact.models import Contact
from mailing.forms import StyleMixin


class ContactCreateForm(StyleMixin, ModelForm):
    """ Форма для создания пользователя вручную. """
    class Meta:
        model = Contact
        fields = '__all__'
