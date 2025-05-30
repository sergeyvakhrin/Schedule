from datetime import datetime, timedelta
from itertools import pairwise
from os import replace

from django.contrib import admin
from django.contrib.admin import widgets
from django.contrib.admin.options import BaseModelAdmin
from django.contrib.admin.widgets import AdminDateWidget, FilteredSelectMultiple, ManyToManyRawIdWidget
from django.core.cache import cache
from django.db import models
from django.forms import BooleanField, ModelForm, fields, DateInput
from django import forms
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_time

from balance.models import Balance
from balance.services import create_balance
from mailing.models import Lesson, Audience, StaffPerson, Student, GroupStudents, Discipline, ReportLesson, SingUpLesson
from mailing.services import clean_lessonform_create, get_date_time_for_form_create, lesson_validata, \
    get_data_to_lesson_validata
from users.models import User, CHOICES_USER


class StyleMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for fild_name, fild in self.fields.items():
            if isinstance(fild, BooleanField):
                fild.widget.attrs['class'] = 'form-check-input'
            else:
                fild.widget.attrs['class'] = 'form-control'


class LessonFormCreate(StyleMixin, ModelForm):
    """ Форма для создания урока """
    # filter_horizontal = ('student',)

    student = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=FilteredSelectMultiple("Студенты", is_stacked=False), required=False,
    )
    groupstudents = forms.ModelMultipleChoiceField(
        queryset=GroupStudents.objects.all(),
        widget=FilteredSelectMultiple("Группы", is_stacked=False), required=False,
    )

    class Meta:
        model = Lesson
        fields = ['date_lesson', 'time_lesson', 'period', 'discipline', 'description', 'staffPerson', 'audience', 'student', 'groupstudents', 'price']

    class Media:
        css = {'all': ['admin/css/widgets.css']}
        js = ['/admin/jsi18n/']

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(LessonFormCreate, self).__init__(*args, **kwargs)

        self.fields['student'].label = ''
        self.fields['groupstudents'].label = ''
        self.fields['price'].label = 'Цена для каждого пришедшего на урок.'

        auth_user = self.request.user

        if list(self.request.GET.keys()):
            date_time_slot = list(self.request.GET.keys())[0]
            self.date_slot, self.time_slot, self.discipline, self.description, self.staffPerson, self.audience, self.student, self.groupstudents, self.price, self.is_active = get_date_time_for_form_create(date_time_slot)
            self.discipline = None if self.discipline == "None" else self.discipline
            self.staffPerson = None if self.staffPerson == "None" else self.staffPerson
            self.audience = None if self.audience == "None" else self.audience
            self.student = None if self.student == "None" else self.student
            self.groupstudents = None if self.groupstudents == "None" else self.groupstudents

            self.fields['staffPerson'].queryset = StaffPerson.objects.filter(start_time__lte=self.time_slot, stop_time__gte=self.time_slot)

            if self.discipline:
                discipline = Discipline.objects.filter(pk=self.discipline).first()
                self.fields['discipline'].initial = discipline
            if self.staffPerson:
                staffPerson = StaffPerson.objects.filter(pk=self.staffPerson).first()
                self.fields['staffPerson'].initial = staffPerson
            if auth_user.status == 'staff':
                self.fields['staffPerson'].initial = auth_user.user_staff
                self.fields['staffPerson'].disabled = True
            if self.audience:
                audience = Audience.objects.filter(pk=self.audience).first()
                self.fields['audience'].initial = audience
            if self.student:
                student = Student.objects.filter(pk=self.student).first()
                self.fields['student'].initial = student
            if self.groupstudents:
                groupstudents = GroupStudents.objects.filter(pk=self.groupstudents).first()
                self.fields['groupstudents'].initial = groupstudents

            # Добавляем отображение календаря при указании даты
            self.fields['date_lesson'] = forms.DateField(widget=forms.TextInput(attrs={
                'class': 'datepicker form-control',
                'type': 'date',
            }),
                initial=self.date_slot,
                label='Дата',
            )
            self.fields['time_lesson'].initial = self.time_slot

        else:
            print('LessonFormCreate')
            # self.date_slot =
            # self.time_slot =
            # self.discipline =
            # self.description =
            # self.staffPerson =
            # self.audience =
            # self.student =
            # self.groupstudents =
            # self.price =
            # self.is_active =

    def clean(self):
        """ Контроль изменения уроков. Уроков во временнОм слоте не должно быть больше, чем аудиторий. """
        res = clean_lessonform_create(self)
        if not res[0]:
            raise forms.ValidationError(res[1])
        return self.cleaned_data

    def clean_discipline(self):
        """ Контроль выбора урока """
        cleaned_data = self.cleaned_data['discipline']
        if self.cleaned_data['discipline'] is None:
            raise forms.ValidationError("Выберите дисциплину.")
        return cleaned_data


class LessonFormUpdate(StyleMixin, ModelForm):
    """ Форма для обновления урока """

    student = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=FilteredSelectMultiple("Студенты", is_stacked=False), required=False,
    )
    groupstudents = forms.ModelMultipleChoiceField(
        queryset=GroupStudents.objects.all(),
        widget=FilteredSelectMultiple("Группы", is_stacked=False), required=False,
    )

    class Meta:
        model = Lesson
        exclude = ('add_lesson', 'disabled_true', 'change_disabled_true')
        # fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(LessonFormUpdate, self).__init__(*args, **kwargs)

        self.fields['student'].label = ''
        self.fields['groupstudents'].label = ''

        auth_user = self.request.user
        lesson = self.instance
        staff = lesson.staffPerson

        self.fields['period'].disabled = True
        self.fields['staffPerson'].disabled = True
        self.fields['date_lesson'].disabled = True
        self.fields['time_lesson'].disabled = True
        self.fields['discipline'].disabled = True
        self.fields['audience'].disabled = True
        self.fields['student'].disabled = True
        self.fields['groupstudents'].disabled = True
        self.fields['price'].disabled = True
        self.fields['is_active'].disabled = True

        if staff:
            if auth_user == staff.name: # Если свой урок, разрешаем изменять.
                self.fields['date_lesson'].disabled = False
                self.fields['time_lesson'].disabled = False
                self.fields['discipline'].disabled = False
                self.fields['audience'].disabled = False
                self.fields['student'].disabled = False
                self.fields['groupstudents'].disabled = False
                self.fields['is_active'].disabled = False

        if auth_user.has_perm('mailing.delete_lesson'):
            self.fields['date_lesson'].disabled = False
            self.fields['time_lesson'].disabled = False
            self.fields['discipline'].disabled = False
            self.fields['staffPerson'].disabled = False
            self.fields['audience'].disabled = False
            self.fields['student'].disabled = False
            self.fields['groupstudents'].disabled = False
            self.fields['price'].disabled = False
            self.fields['is_active'].disabled = False

        if lesson.is_active == True:
            self.fields['date_lesson'].disabled = True
            self.fields['time_lesson'].disabled = True
            self.fields['discipline'].disabled = True
            self.fields['staffPerson'].disabled = True
            self.fields['audience'].disabled = True
            self.fields['student'].disabled = True
            self.fields['groupstudents'].disabled = True
            self.fields['price'].disabled = True
            if not auth_user.has_perm('mailing.can_edit_is_active'):
                self.fields['is_active'].disabled = True


    # Добавляем отображение календаря при указании даты
    date_lesson = forms.DateField(widget=forms.TextInput(attrs={
        'class': 'datepicker',
        'type': 'date',
    }), label='Дата')

    def clean_date_lesson(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['date_lesson']
        if 'date_lesson' in self.changed_data:
            date_control, time_control, audience_control, staffPerson, student_list, group_list = get_data_to_lesson_validata(self)

            control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list)
            if not control_ok:
                raise forms.ValidationError(message_mistake)

        return cleaned_data

    def clean_time_lesson(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['time_lesson']
        if 'time_lesson' in self.changed_data:
            date_control, time_control, audience_control, staffPerson, student_list, group_list = get_data_to_lesson_validata(self)

            control_ok, message_mistake = lesson_validata(date_control, time_control, audience_control, staffPerson, student_list, group_list)
            if not control_ok:
                raise forms.ValidationError(message_mistake)

        return cleaned_data

    def clean_staffPerson(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['staffPerson']
        if cleaned_data == None:
            return cleaned_data
        if 'staffPerson' in self.changed_data:
            date_control, time_control, _, _, _, _ = get_data_to_lesson_validata(self)
            staffPerson_control = self.cleaned_data['staffPerson']
            if Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control, staffPerson=staffPerson_control).exists():
                raise forms.ValidationError(f"Преподаватель {staffPerson_control.name} в это время занят! Выберите другого преподавателя или другое время.")
        return cleaned_data

    def clean_audience(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['audience']
        if cleaned_data is None:
            return cleaned_data
        # Удаляем кеш, если меняется аудитория. Что бы в расписании сменился кеш
        cache.clear()
        if 'audience' in self.changed_data:
            date_control, time_control, _, _, _, _ = get_data_to_lesson_validata(self)
            audience_control = get_object_or_404(Audience, pk=int(self.data.get('audience')))
            if Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control, audience=audience_control).exists():
                raise forms.ValidationError(f"Аудитория {audience_control.name} в это время занята! Выберите другую аудиторию или другое время.")
        return cleaned_data

    def clean_student(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['student']
        if cleaned_data is None:
            return cleaned_data
        if 'student' in self.changed_data:
            date_control, time_control, _, _, _, _ = get_data_to_lesson_validata(self)
            student_list = self.cleaned_data['student']

            # Очищаем список студентов, что бы можно было изменять урок
            lesson = self.instance
            lesson.student.clear()

            for student in student_list:
                group_list = self.instance.groupstudents.all()
                print('БАГ!!!', group_list) # TODO: БАГ!!! При изменении урока. Если убираем группу к которой состоит ученик и ставим ученика, то дает изменить только со второго раза.
                # TODO: Вероятно нужно валидировать эти два поля совместно в def clean(self)
                for group in group_list:
                    students_in_group_list = group.users.values_list('id', flat=True)
                    if student.name.pk in list(students_in_group_list):
                        raise forms.ValidationError(f"Ученик {student.name} в составе группы, которую поставили в этот урок! Уберите ученика из урока, так как он уже будет с группой на создаваемом уроке.")
                if Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control, student=student).exists():
                    raise forms.ValidationError(f"Ученик {student.name} в это время уже учится! Выберите другое время.")

            # Возвращаем список студентов
            lesson.student.set(student_list)

        return cleaned_data

    def clean_groupstudents(self):
        """ Контроль изменения уроков. """
        cleaned_data = self.cleaned_data['groupstudents']
        if 'groupstudents' in self.changed_data:
            date_control, time_control, _, _, _, _ = get_data_to_lesson_validata(self)
            group_list = self.cleaned_data['groupstudents']

            # Очищаем список групп, что бы можно было изменять урок
            lesson = self.instance
            lesson.groupstudents.clear()

            for group in group_list:
                student_list = self.instance.student.all()
                students_in_group_list = group.users.values_list('id', flat=True)
                for student in student_list:
                    if student.name.pk in list(students_in_group_list):
                        raise forms.ValidationError(f"Ученик {student.name} в составе группы, которую поставили в этот урок! Уберите ученика из урока, так как он уже будет с группой на создаваемом уроке.")
                if Lesson.objects.filter(date_lesson=date_control, time_lesson=time_control, groupstudents=group).exists():
                    raise forms.ValidationError(f"Группа {group.name} в это время уже учится! Выберите другое время.")

            # Возвращаем список групп
            lesson.groupstudents.set(group_list)

        return cleaned_data

    def clean_discipline(self):
        """ Контроль выбора урока """
        cleaned_data = self.cleaned_data['discipline']
        if self.cleaned_data['discipline'] is None:
            raise forms.ValidationError("Выберите дисциплину.")
        return cleaned_data

    def clean_is_active(self):
        """ Отслеживаем изменение поля в уроке который еще не начался. """
        initial_is_active = self.initial['is_active']
        cleaned_data = self.cleaned_data['is_active']
        if initial_is_active == cleaned_data:
            return cleaned_data

        date_lesson = self.cleaned_data['date_lesson']
        time_lesson = self.cleaned_data['time_lesson']
        datetime_lesson_str = f'{date_lesson} {time_lesson}'
        datetime_lesson = datetime.strptime(datetime_lesson_str, '%Y-%m-%d %H:%M:%S')
        date_now = datetime.now()
        if datetime_lesson > date_now:
            raise forms.ValidationError('Нельзя завершить урок, время которого еще на наступило!')

        if not initial_is_active and cleaned_data and not self.cleaned_data.get('groupstudents') and not self.cleaned_data.get('student'):
            raise forms.ValidationError('Нельзя завершить урок, в котором нет учеников или групп!')

        if not initial_is_active and cleaned_data and not self.cleaned_data.get('staffPerson'):
            raise forms.ValidationError('Нельзя завершить урок без преподавателя!')


        # Работаем с Абонементом и балансами ученика и учителя если урок завершен

        return cleaned_data


class AdminLessonForm(ModelForm):
    """ Форма для создания урока """
    class Meta:
        model = Lesson
        fields = '__all__'

    def clean(self):
        """ Контроль изменения уроков. Уроков во временнОм слоте не должно быть больше, чем аудиторий. """
        res = clean_lessonform_create(self) # TODO: Валидация только на создание. На обновление не работает!!!
        if not res[0]:
            raise forms.ValidationError(res[1])
        return self.cleaned_data

    def clean_discipline(self):
        """ Контроль выбора урока """
        cleaned_data = self.cleaned_data['discipline']
        if self.cleaned_data['discipline'] is None:
            raise forms.ValidationError("Выберите дисциплину.")
        return cleaned_data


class StaffForm(StyleMixin, ModelForm):
    """ Форма для изменения данных работника. """

    class Meta:
        model = StaffPerson
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(StaffForm, self).__init__(*args, **kwargs)


class StudForm(StyleMixin, ModelForm):
    """ Форма для изменения данных учащегося. """

    class Meta:
        model = Student
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(StudForm, self).__init__(*args, **kwargs)


class DiscipForm(StyleMixin, ModelForm):
    """ Форма для изменения данных дисциплины. """

    class Meta:
        model = Discipline
        fields = '__all__'


class AudienForm(StyleMixin, ModelForm):
    """ Форма для изменения данных дисциплины. """

    class Meta:
        model = Audience
        fields = '__all__'
        exclude = ('discipline',)


class GroupForm(StyleMixin, ModelForm):
    """ Форма для изменения данных дисциплины. """

    users = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=FilteredSelectMultiple("Студенты", is_stacked=False), required=False,
    )

    class Meta:
        model = GroupStudents
        fields = '__all__'

    # TODO: передавать в форму только учеников

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(GroupForm, self).__init__(*args, **kwargs)
        self.fields['users'].queryset = User.objects.filter(status='student')

        self.fields['users'].label = ''


class ReportLessonForm(StyleMixin, ModelForm):
    """ Форма для изменения отчета периодических уроков """
    class Meta:
        model = ReportLesson
        exclude = ('lesson', 'is_active', 'price', )

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        super(ReportLessonForm, self).__init__(*args, **kwargs)


class SingUpLessonUser(StyleMixin, ModelForm):
    """ Форма для создания записи на урок зарегистрированного пользователя """
    class Meta:
        model = SingUpLesson
        fields = ['user', 'discipline', 'date_lesson', 'time_lesson', 'description', 'phone']

    # TODO: user и discipline передавать в форму для авто подстановки и запрещать редактирование

    date_lesson = forms.DateField(widget=forms.TextInput(attrs={
        'class': 'datepicker',
        'type': 'date',
    }), label='Желаемая дата урока')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SingUpLessonUser, self).__init__(*args, **kwargs)

        self.fields['user'].initial = self.request.user
        self.fields['user'].disabled = True

        self.fields['phone'].widget = forms.HiddenInput()
        self.fields['phone'].initial = self.request.user.phone


        discipline_pk = list(self.request.GET.keys())[0]
        self.fields['discipline'].initial = Discipline.objects.filter(pk=discipline_pk).first()
        self.fields['discipline'].disabled = True

    def clean_date_lesson(self):
        """ Записаться можно только на будущие уроки """
        cleaned_data = self.cleaned_data['date_lesson']
        date_now = datetime.now().date()
        if self.cleaned_data['date_lesson']  <= date_now:
            raise forms.ValidationError("Записаться можно только на следующий день от текущего!!!")
        return cleaned_data


class SingUpLessonGuest(StyleMixin, ModelForm):
    """ Форма для создания записи на урок не зарегистрированного пользователя """
    class Meta:
        model = SingUpLesson
        fields = ['guest', 'phone', 'discipline', 'date_lesson', 'time_lesson', 'description']

    # TODO: discipline передавать в форму для авто подстановки и запрещать редактирование

    date_lesson = forms.DateField(widget=forms.TextInput(attrs={
        'class': 'datepicker',
        'type': 'date',
    }), label='Желаемая дата урока')

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.request = kwargs.pop('request')
        super(SingUpLessonGuest, self).__init__(*args, **kwargs)

        discipline_pk = list(self.request.GET.keys())[0]
        self.fields['discipline'].initial = Discipline.objects.filter(pk=discipline_pk).first()
        self.fields['discipline'].disabled = True

    def clean_date_lesson(self):
        """ Записаться можно только на будущие уроки """
        cleaned_data = self.cleaned_data['date_lesson']
        date_now = datetime.now().date()
        if self.cleaned_data['date_lesson']  <= date_now:
            raise forms.ValidationError("Записаться можно только на следующий день от текущего!!!")
        return cleaned_data


class SingUpLessonUpdate(StyleMixin, ModelForm):
    """ Форма для изменения записи на урок """
    class Meta:
        model = SingUpLesson
        fields = ['user', 'guest', 'phone', 'discipline', 'date_lesson', 'time_lesson', 'description', 'is_active']

    def __init__(self, *args, **kwargs):
        """ Получаем доступ к request """
        self.instance = kwargs.get('instance')
        super(SingUpLessonUpdate, self).__init__(*args, **kwargs)

        self.fields['user'].disabled = True
        self.fields['guest'].disabled = True
        self.fields['guest'].label = 'Гость'
        self.fields['phone'].disabled = True
        self.fields['discipline'].disabled = True
        self.fields['date_lesson'].disabled = True
        self.fields['time_lesson'].disabled = True
        self.fields['description'].disabled = True

        if self.instance.user:
            self.fields['guest'].widget = forms.HiddenInput()
        if self.instance.guest:
            self.fields['user'].widget = forms.HiddenInput()



