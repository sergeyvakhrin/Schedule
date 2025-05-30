from datetime import datetime, timedelta
import os

from django.contrib.auth.models import Group, Permission
from django.db.models import Q
import random
from calendar import Calendar
from itertools import chain

from click import style
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models.aggregates import Sum
from django.forms import inlineformset_factory
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.template.context_processors import request
from django.template.response import TemplateResponse
from django.urls import reverse_lazy, reverse
from django.utils.dateparse import parse_time
from django.views import View
from django.views.generic.edit import FormMixin, ModelFormMixin
from redis.commands.search.reducers import count

from balance.models import Balance, Subscription
from balance.services import create_balance, delete_balance, get_balance, update_balance
from blog.models import Blog
from config import settings
from config.settings import MEDIA_ROOT
from mailing.forms import LessonFormCreate, LessonFormUpdate, StaffForm, StudForm, GroupForm, DiscipForm, AudienForm, \
    ReportLessonForm, SingUpLessonUser, SingUpLessonGuest, SingUpLessonUpdate
from mailing.models import Lesson, StaffPerson, Discipline, Audience, GroupStudents, Student, DateSchedule, \
    CHOICES_TIME_LESSON, ReportLesson, SingUpLesson
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from mailing.services import get_month_year, get_content_if, get_content_else, get_head_get_context_data, \
    get_student_group_list, get_staff_person, create_period_lesson, lesson_report_delete, perms_user_validate, \
    get_staff, get_day_content, message_to_users
from users.forms import UserProfileForm
from users.models import User


def home(request):
    """ Контроллер стартовой страницы """
    # blogs = Blog.objects.filter(is_published=True).order_by('?')
    # if blogs:
    #     blog_1 = next(blogs.iterator())
    # else:
    #     blog_1 = None

    discip = Discipline.objects.filter(is_active=True).order_by('name')

    context = {
        # 'blog_list': blogs.order_by('?')[:3],
        # 'blog_1': blog_1,
        # 'blog_all': blogs.order_by('?'),
        'discip': discip,
    }
    return render(request, 'mailing/home.html', context)


class LessonListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод всех уроков """
    model = Lesson
    permission_required = 'mailing.view_lesson'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)
        object_content = ''
        context, month, year = get_head_get_context_data(self, context, object_content)

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month).select_related(
        'discipline', 'staffPerson', 'audience').prefetch_related('student', 'groupstudents').only(
                                                                                                'time_lesson',
                                                                                                'date_lesson',
                                                                                                'period',
                                                                                                'discipline',
                                                                                                'description',
                                                                                                'staffPerson',
                                                                                                'audience',
                                                                                                'price',
                                                                                                'is_active',
                                                                                                'add_lesson',
                                                                                                'disabled_true',
                                                                                                'change_disabled_true'
                                                                                            )

        auth_user = self.request.user

        if queryset_db:
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=True)
        else:
            context = get_content_else(auth_user, context, month, year)
        return context


class LessonCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание урока """
    model = Lesson
    form_class = LessonFormCreate
    permission_required = 'mailing.add_lesson'

    # TODO реализовать def get_queryset передача в форму доступных слотов времени

    def get_form_kwargs(self):
        """ Передаем request в forms """
        kwargs = super(LessonCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


    def get_success_url(self):
        """ Создаем отчет о созданных периодических уроках. """
        student_list = self.object.student.all()
        group_list = self.object.groupstudents.all()
        staffperson = self.object.staffPerson
        price = self.object.price
        lesson = self.object

        if lesson.period is None:
            message_to_users([lesson], staffperson, student_list, group_list, 0)

        create_balance(lesson, student_list, group_list, staffperson, price)

        period = self.object.period
        if period:
            create_period_lesson(self)
            return reverse_lazy('mailing:creation_report')
        return reverse_lazy('mailing:lesson_schedule')


class LessonReportCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание урока из отчета созданных уроков """
    model = Lesson
    form_class = LessonFormCreate
    permission_required = 'mailing.add_lesson'
    success_url = reverse_lazy('mailing:lesson_create_report',)

    # TODO реализовать def get_queryset передача в форму доступных слотов времени

    def get_form_kwargs(self):
        """ Передаем request в forms """
        kwargs = super(LessonReportCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class ReportLessonListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод отчета о создании уроков """
    model = ReportLesson
    permission_required = 'mailing.view_reportlesson'

    def get_queryset(self):
        """ Сортируем по дате и времени """
        return ReportLesson.objects.all().order_by('date_lesson', 'time_lesson')


class ReportLessonDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер для просмотра периодических уроков """
    model = ReportLesson
    permission_required = 'mailing.view_reportlesson'


class ReportLessonUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер изменения периодических уроков """
    model = ReportLesson
    form_class = ReportLessonForm
    permission_required = 'mailing.change_reportlesson'
    success_url = reverse_lazy('mailing:creation_report', )


class ReportLessonDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления периодического урока """
    model = ReportLesson
    permission_required = 'mailing.delete_reportlesson'
    success_url = reverse_lazy('mailing:creation_report', )

    def form_valid(self, form):
        """ Находим урок в модели Lesson и удаляем """
        self.object.lesson.delete()
        return super().form_valid(form)


class ReportLessonDeleteListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер отмены создания периодических уроков """
    model = ReportLesson
    permission_required = 'mailing.view_reportlesson'

    def dispatch(self, request, *args, **kwargs):
        """ Вызываем функцию удаления созданных периодических уроков """
        lesson_report_delete()
        return super().dispatch(request, *args, **kwargs)


class LessonDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Просмотр урока """
    model = Lesson
    permission_required = 'mailing.view_lesson'


class LessonUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Изменение урока """
    model = Lesson
    form_class = LessonFormUpdate
    permission_required = 'mailing.change_lesson'

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(LessonUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def get_success_url(self):
        """ Выбираем куда идем далее """
        student_list = self.object.student.all()
        group_list = self.object.groupstudents.all()
        staffperson = self.object.staffPerson
        price = self.object.price
        # lesson = self.objectlesson = self.object  # TODO: странная запись, а главное все работало с ней
        lesson = self.object

        message_to_users([lesson], staffperson, student_list, group_list, 1)

        update_balance(lesson, student_list, group_list, staffperson, price)

        return reverse_lazy('mailing:lesson_schedule', )


class LessonDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Удаление урока """
    model = Lesson
    permission_required = 'mailing.delete_lesson'

    # TODO: добавить запрет удаления. Переводить в is_active = False

    def get_success_url(self):
        """ Выбираем куда идем далее """
        lesson = self.object
        delete_balance(lesson)
        return reverse_lazy('mailing:lesson_schedule', )


########################################################


class StaffPersonListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод уроков в расписание преподавателя """
    model = StaffPerson
    permission_required = 'mailing.view_staffperson'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        auth_user = self.request.user

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month, staffPerson=object_content)
        if queryset_db.exists():
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year, object_content)
        return context


class StaffListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер отображения всех работников. """
    model = StaffPerson
    permission_required = 'mailing.view_staffperson'
    template_name = 'mailing/staff_list.html'

    def get_queryset(self):
        """ Выборка is_active """
        user = self.request.user
        if user.has_perm('mailing.change_staffperson'):
            return StaffPerson.objects.filter().order_by('-is_active').order_by('name__last_name', 'name__first_name')
        return StaffPerson.objects.filter(is_active=True).order_by('name__last_name', 'name__first_name')


class StaffDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей работников """
    model = StaffPerson
    permission_required = 'mailing.view_staffperson'
    template_name = 'mailing/staff_detail.html'

    def get_context_data(self, *args, **kwargs):
        """ Считаем баланс """
        user = self.object.name

        get_balance(user)

        return super().get_context_data(*args, **kwargs)


class StaffUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления работника """
    model = User
    form_class = UserProfileForm
    template_name = 'mailing/staff_form.html'
    permission_required = 'mailing.change_staffperson'
    success_url = reverse_lazy('mailing:staff_list', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(StaffUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def get_context_data(self, **kwargs):
        """ Выводим в одном окне две формы моделей StaffPerson и User """
        context_data = super().get_context_data(**kwargs)
        UserFormset = inlineformset_factory(User, StaffPerson, StaffForm, extra=1, can_delete=False)
        if self.request.method == "POST":
            context_data['formset'] = UserFormset(self.request.POST, instance=self.object)
        else:
            context_data['formset'] = UserFormset(instance=self.object)
        return context_data

    def form_valid(self, form):
        """ Выводим в одном окне две формы моделей StaffPerson и User """
        context_data = self.get_context_data()
        formset = context_data['formset']
        if form.is_valid() and formset.is_valid():
            formset.instance = self.object
            formset.save()
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form, formset=formset))


class StaffDeleteView(DeleteView):
    """  """
    model = StaffPerson
    permission_required = 'mailing.delete_staffperson'
    success_url = reverse_lazy('mailing.staff_list')

    def form_valid(self, form):
        """ Удаление записи в таблице Касса """
        obj_form = self.object

        obj_form.name.delete()

        return super().form_valid(form)


#######################################################


class DisciplinesListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Discipline
    permission_required = 'mailing.view_discipline'
    template_name = 'mailing/discipline_list.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        auth_user = self.request.user

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month, discipline=object_content)
        if queryset_db.exists():
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=True)
        else:
            context = get_content_else(auth_user, context, month, year, object_content)
        return context


class DiscipListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех дисциплин. """
    # model = Discipline
    permission_required = 'mailing.view_discipline'
    template_name = 'mailing/discip_list.html'

    def get_queryset(self):
        return Discipline.objects.all().order_by('name')


class DiscipDetailView(DetailView):
    """ Контроллер деталей дисциплин """
    model = Discipline
    # permission_required = 'mailing.view_discipline'
    template_name = 'mailing/discip_detail.html'

    # TODO: Добавить в вывод формы список преподавателей дисциплины


class DiscipUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных дисциплин """
    model = Discipline
    permission_required = 'mailing.change_discipline'
    template_name = 'mailing/discip_form.html'
    form_class = DiscipForm
    success_url = reverse_lazy('mailing:discip_list', )


class DiscipCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание дисциплины """
    model = Discipline
    permission_required = 'mailing.add_discipline'
    form_class = DiscipForm
    template_name = 'mailing/discip_form.html'
    success_url = reverse_lazy('mailing:discip_list',)


#######################################################


class AudienceListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Audience
    permission_required = 'mailing.view_audience'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        auth_user = self.request.user

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month, audience=object_content)
        if queryset_db.exists():
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content ,btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year, object_content)
        return context


class AudienListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех аудиторий. """
    model = Audience
    permission_required = 'mailing.view_audience'
    template_name = 'mailing/audien_list.html'


class AudienDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей аудиторий """
    model = Audience
    permission_required = 'mailing.view_audience'
    template_name = 'mailing/audien_detail.html'

    # TODO: Добавить в вывод формы список преподавателей дисциплины


class AudienUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных аудиторий """
    model = Audience
    permission_required = 'mailing.change_audience'
    template_name = 'mailing/audien_form.html'
    form_class = AudienForm
    success_url = reverse_lazy('mailing:audien_list', )


class AudienCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание аудитории """
    model = Audience
    permission_required = 'mailing.add_audience'
    form_class = AudienForm
    template_name = 'mailing/audien_form.html'
    success_url = reverse_lazy('mailing:audien_list',)


#######################################################


class StudentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Student
    permission_required = 'mailing.view_student'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        auth_user = self.request.user

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month, student=object_content)
        if queryset_db.exists():
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year, object_content)
        return context


class StudListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех учащихся. """
    model = Student
    permission_required = 'mailing.view_student'
    template_name = 'mailing/stud_list.html'

    def get_queryset(self):
        """ Выборка is_active """
        user = self.request.user
        if user.has_perm('mailing.change_student'):
            return Student.objects.filter().order_by('-is_active').order_by('name__last_name', 'name__first_name')
        return Student.objects.filter(is_active=True).order_by('name__last_name', 'name__first_name')


class StudDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей ученика """
    model = Student
    permission_required = 'mailing.view_student'
    template_name = 'mailing/stud_detail.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Считаем баланс """
        context = super().get_context_data(**kwargs)

        user = self.object.name
        auth_user = self.request.user
        if user == auth_user or auth_user.status != 'student':
            context['user_subscription'] = Subscription.objects.filter(student=user.student, is_active=False)

        get_balance(user)

        return context


class StudUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных учащегося """
    model = User
    form_class = UserProfileForm
    permission_required = 'mailing.change_student'
    template_name = 'mailing/stud_form.html'
    success_url = reverse_lazy('mailing:stud_list', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(StudUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def get_context_data(self, **kwargs):
        """ Выводим в одном окне две формы моделей StaffPerson и User """
        context_data = super().get_context_data(**kwargs)
        UserFormset = inlineformset_factory(User, Student, StudForm, extra=1, can_delete=False)
        if self.request.method == "POST":
            context_data['formset'] = UserFormset(self.request.POST, instance=self.object)
        else:
            context_data['formset'] = UserFormset(instance=self.object)
        return context_data

    def form_valid(self, form):
        """ Выводим в одном окне две формы моделей Student и User """
        context_data = self.get_context_data()
        formset = context_data['formset']
        if form.is_valid() and formset.is_valid():
            formset.instance = self.object
            formset.save()
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form, formset=formset))


class StudDeleteView(DeleteView):
    """  """
    model = Student
    permission_required = 'mailing.delete_student'
    success_url = reverse_lazy('mailing.stud_list')

    def form_valid(self, form):
        """ Удаление записи в таблице Касса """
        obj_form = self.object

        obj_form.name.delete()

        return super().form_valid(form)


#######################################################


class GroupStudentsListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода расписания по группам. """
    model = GroupStudents
    permission_required = 'mailing.view_groupstudents'
    template_name = 'mailing/groupstudents_list.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        auth_user = self.request.user

        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month, groupstudents=object_content)
        if queryset_db.exists():
            context = get_content_if(auth_user, context, month, year, queryset_db, object_content, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year, object_content)
        return context


class GroupListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех групп. """
    # model = GroupStudents
    permission_required = 'mailing.view_groupstudents'
    template_name = 'mailing/group_list.html'

    def get_queryset(self):
        """ Сортировка по is_active """
        return GroupStudents.objects.all().order_by('-is_active', 'name')


class GroupDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей групп. """
    model = GroupStudents
    template_name = 'mailing/group_detail.html'
    permission_required = 'mailing.view_groupstudents'

    # TODO: Добавить отображение списка состава группы


class GroupUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных групп. """
    model = GroupStudents
    form_class = GroupForm
    template_name = 'mailing/group_form.html'
    permission_required = 'mailing.change_groupstudents'
    success_url = reverse_lazy('mailing:group_list', )

    # TODO: Добавить отображение списка состава группы
    # TODO: Баг!!! При добавлении учащегося в группу, нужно проверять все уроки, что бы не было одновременных уроков этого ученика и этой группы


class GroupCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание группы """
    model = GroupStudents
    form_class = GroupForm
    template_name = 'mailing/group_form.html'
    permission_required = 'mailing.add_groupstudents'
    success_url = reverse_lazy('mailing:group_list',)


class GroupDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """  Удаление группы """
    model = GroupStudents
    permission_required = 'mailing.delete_groupstudents'
    success_url = reverse_lazy('mailing:group_list',)


#######################################################


class DateScheduleListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = DateSchedule
    permission_required = 'mailing.view_dateschedule'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для расписания """
        context = super().get_context_data(**kwargs)

        date_form = self.request.GET.get('datepicker')
        if date_form == '' or date_form == "Время":
            date_now = datetime.now()
            context['datepicker'] = str(date_now.date())
        else:
            date_form = date_form.replace(' ', '')
            date_form = date_form.replace('.', '')
            date_form = date_form.replace('-', '')
            try:
                date_now = datetime.strptime(date_form, '%Y%m%d')
            except:
                date_now = datetime.strptime(date_form, '%d%m%Y')
            context['datepicker'] = str(date_now.date())

        context['date_for_date'] = date_now

        queryset_db = Lesson.objects.filter(date_lesson=date_now.date()).select_related(
        'discipline', 'staffPerson', 'audience').prefetch_related('student', 'groupstudents').only(
                                                                                                'time_lesson',
                                                                                                'date_lesson',
                                                                                                'period',
                                                                                                'discipline',
                                                                                                'description',
                                                                                                'staffPerson',
                                                                                                'audience',
                                                                                                'price',
                                                                                                'is_active',
                                                                                                'add_lesson',
                                                                                                'disabled_true',
                                                                                                'change_disabled_true'
                                                                                            )

        context['head_table'] = ['Кабинет', 'Время']
        for time_slots in CHOICES_TIME_LESSON:
            time_slot = time_slots[1]
            if time_slot == '------':
                continue
            context['head_table'].append(time_slot)

        auth_user = self.request.user
        key = f'key_lessons_day_{date_now.date()}_{hash(tuple(queryset_db))}'

        # # Низкоуровневое кеширование данных на Главной странице
        if not settings.CACHE_ENABLED:
            # Если кеширование выключено, получаем данные с базы
            context = get_day_content(auth_user, context, date_now.date(), queryset_db)
            print("CACHE OFF")
            return context

        if key:
            key_lessons = f'key_lessons_{auth_user}{key}'
            # Получаем данные по ключу
            time_slot = cache.get(key_lessons)
            if time_slot is None:
                print("Получаем из базы")
                context = get_day_content(auth_user, context, date_now.date(), queryset_db)

                # Записываем данные с ключом
                cache.set(key_lessons, context['time_slot'])
                return context
            context['time_slot'] = time_slot
            return context
        return context


######################################################


class SingUpLessonListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех записей на уроки """
    model = SingUpLesson
    permission_required = 'mailing.view_singuplesson'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        return SingUpLesson.objects.all().order_by('is_active')


class SingUpLessonIsActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод обработанных записей на уроки """
    model = SingUpLesson
    permission_required = 'mailing.view_singuplesson'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        return SingUpLesson.objects.filter(is_active=True)


class SingUpLessonNotActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод не обработанных записей на уроки """
    model = SingUpLesson
    permission_required = 'mailing.view_singuplesson'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        return SingUpLesson.objects.filter(is_active=False)


class SingUpLessonUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер изменения записи на урок  """
    model = SingUpLesson
    form_class = SingUpLessonUpdate
    permission_required = 'mailing.change_singuplesson'
    template_name = 'mailing/singuplesson_form.html'
    success_url = reverse_lazy('mailing:singup_list', )


class SingUpLessonUserCreateView(CreateView):
    """ Контроллер создания записи на урок для зарегистрированного пользователя """
    model = SingUpLesson
    form_class = SingUpLessonUser
    template_name = 'mailing/singuplesson_form.html'
    success_url = reverse_lazy('mailing:home', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SingUpLessonUserCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class SingUpLessonGuestCreateView(CreateView):
    """ Контроллер создания записи на урок для не зарегистрированного пользователя """
    model = SingUpLesson
    form_class = SingUpLessonGuest
    template_name = 'mailing/singuplesson_form.html'
    success_url = reverse_lazy('mailing:home', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SingUpLessonGuestCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

