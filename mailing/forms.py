from datetime import datetime

from django.db import models
from django.forms import BooleanField, ModelForm
from django import forms

from mailing.models import Lesson, Audience


class StyleMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for fild_name, fild in self.fields.items():
            if isinstance(fild, BooleanField):
                fild.widget.attrs['class'] = 'form-check-input'
            else:
                fild.widget.attrs['class'] = 'form-control'


class LessonForm(StyleMixin, ModelForm):
    """ Форма для создания урока """
    class Meta:
        model = Lesson
        fields = '__all__'

    # Добавляем отображение календаря при указании даты
    date_lesson = forms.DateTimeField(widget=forms.DateTimeInput(attrs={
        'type': 'datetime-local',         # TODO: Убрать отображение времени
        'class': 'form-control'}),
        label='Дата',
        required=True,
        input_formats=['%Y-%m-%d']
    )

    def clean_time_lesson(self):
        """ Контроль изменения уроков. Уроков во временнОм слоте не должно быть больше, чем аудиторий. """
        cleaned_data = self.cleaned_data['time_lesson']
        count = Audience.objects.all().count()
        date_control = self.cleaned_data['date_lesson']
        # date_control = datetime.strptime(date_control, '%Y-%m-%d')
        time_control = self.cleaned_data['time_lesson']
        lesson_count = Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control).count()
        if count == lesson_count:
            raise forms.ValidationError("Все аудитории заняты! Выберите другое время.")
        return cleaned_data

    def clean_discipline(self):
        """ Контроль выбора урока """
        cleaned_data = self.cleaned_data['discipline']
        if self.cleaned_data['discipline'] is None:
            raise forms.ValidationError("Выберите дисциплину.")
        return cleaned_data


class AdminLessonForm(ModelForm):
    """ Форма для создания урока """
    class Meta:
        model = Lesson
        fields = '__all__'

    def clean_time_lesson(self):
        """ Контроль изменения уроков. Уроков во временнОм слоте не должно быть больше, чем аудиторий. """
        cleaned_data = self.cleaned_data['time_lesson']
        count = Audience.objects.all().count()
        date_control = self.cleaned_data['date_lesson']
        # date_control = datetime.strptime(date_control, '%Y-%m-%d')
        time_control = self.cleaned_data['time_lesson']
        lesson_count = Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control).count()
        if count == lesson_count:
            raise forms.ValidationError("Все аудитории заняты! Выберите другое время.")
        return cleaned_data

    def clean_discipline(self):
        """ Контроль выбора урока """
        cleaned_data = self.cleaned_data['discipline']
        if self.cleaned_data['discipline'] is None:
            raise forms.ValidationError("Выберите дисциплину.")
        return cleaned_data










# class CustomModelMultipleChoiceField(forms.ModelMultipleChoiceField):
#     """ Получаем доступ к queryset для фильтрации ManyToMany выводимых данных в форму создания рассылки списка клиентов client_lict
#     https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#     def label_from_instance(self, client_list):
#         return "%s" % client_list.email
#
#
# class MailingForm(StyleMixin, ModelForm):
#
#     def __init__(self, *args, **kwargs):
#         """ Получаем доступ к queryset для фильтрации ManyToMany выводимых данных в форму создания рассылки списка клиентов client_lict
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         self.request = kwargs.pop('request')
#         super(MailingForm, self).__init__(*args, **kwargs)
#         self.fields['client_list'].queryset = Client.objects.filter(owner=self.request.user)
#         self.fields['message_id'].queryset = Message.objects.filter(owner=self.request.user)
#
#     # """ Получаем доступ к queryset для фильтрации ManyToMany выводимых данных в форму создания рассылки списка клиентов client_lict"""
#     # https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c
#     client_list = CustomModelMultipleChoiceField(queryset=None)
#
#     # Добавляем отображение календаря при указании даты
#     date_of_first_dispatch = forms.DateTimeField(widget=forms.DateTimeInput(attrs={
#         'type': 'datetime-local',
#         'class': 'form-control'}),
#         label='Дата первой отправки',
#         required=True,
#         input_formats=['%Y-%m-%d', '%d-%m-%Y']
#         )
#
#     class Meta:
#         model = Mailing
#         exclude = ('owner',)
#
#
# class MailingManagerForm(StyleMixin, ModelForm):
#     """ Прописываем форму для кастомных прав доступа """
#     def __init__(self, *args, **kwargs):
#         """ Получаем доступ к queryset для фильтрации ManyToMany выводимых данных в форму создания рассылки списка клиентов client_lict
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         self.request = kwargs.pop('request')
#         super(MailingManagerForm, self).__init__(*args, **kwargs)
#
#     class Meta:
#         model = Mailing
#         fields = ('is_published',)
#
# class MessageForm(StyleMixin, ModelForm):
#
#     class Meta:
#         model = Message
#         exclude = ('owner', 'is_published', )
#
#
# class ClientForm(StyleMixin, ModelForm):
#
#     def __init__(self, *args, **kwargs):
#         """ Получаем доступ к queryset для фильтрации выводимых данных в форму
#         Метод для проверки уникальности почт в списке клиентов у пользователя
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         self.request = kwargs.pop('request')
#         super(ClientForm, self).__init__(*args, **kwargs)
#
#     def clean_email(self):
#         """ Получаем доступ к queryset для фильтрации выводимых данных в форму
#         Метод для проверки уникальности почт в списке клиентов у пользователя
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         cleaned_data = self.cleaned_data['email']
#         client_list = Client.objects.filter(owner=self.request.user)
#         email_list = [client.email for client in client_list]
#         if cleaned_data in email_list:
#             raise forms.ValidationError('Клиент с такой почтой уже есть в Вашем списке клиентов')
#         return cleaned_data
#
#
#     class Meta:
#         model = Client
#         exclude = ('owner',)