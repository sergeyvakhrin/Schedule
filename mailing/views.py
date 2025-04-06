from datetime import datetime, timedelta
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

from balance.models import Balance
from balance.services import create_balance, update_balance, delete_balance, get_balance
from blog.models import Blog
from config import settings
from mailing.forms import LessonFormCreate, LessonFormUpdate, StaffForm, StudForm, GroupForm, DiscipForm, AudienForm, \
    ReportLessonForm
from mailing.models import Lesson, StaffPerson, Discipline, Audience, GroupStudents, Student, DateSchedule, \
    CHOICES_TIME_LESSON, ReportLesson
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from mailing.services import get_month_year, get_content_if, get_content_else, get_head_get_context_data, \
    get_student_group_list, get_staff_person, create_period_lesson, lesson_report_delete, perms_user_validate
from users.forms import UserProfileForm
from users.models import User


def home(request):

    # # Низкоуровневое кеширование данных на Главной странице
    # if settings.CACHE_ENABLED:
    #     key_blogs = f'key_blogs_{Blog.objects.filter(is_published=True)}'
    #     key_mailings = f'key_mailings_{Mailing.objects.all()}'
    #     key_mailings_is_published = f'key_mailings_is_published_{Mailing.objects.filter(is_published=True)}'
    #     key_clients = f'key_clients_{Client.objects.values('email').distinct()}'
    #
    #     # Получаем данные по ключу
    #     blogs = cache.get(key_blogs)
    #     mailings = cache.get(key_mailings)
    #     mailings_is_published = cache.get(key_mailings_is_published)
    #     clients = cache.get(key_clients)
    #
    #     if blogs is None or mailings is None or mailings_is_published is None or clients is None:
    #         blogs = Blog.objects.filter(is_published=True)
    #         mailings = Mailing.objects.all()
    #         mailings_is_published = Mailing.objects.filter(is_published=True)
    #         clients = Client.objects.values('email').distinct()
    #
    #         # Записываем данные с ключем
    #         cache.set(key_blogs, blogs)
    #         cache.set(key_mailings, mailings)
    #         cache.set(key_mailings_is_published, mailings_is_published)
    #         cache.set(key_clients, clients)
    #
    # else:
    #     # Если кеширование выключено, получаем данные с базы
    #     blogs = Blog.objects.filter(is_published=True)
    #     mailings = Mailing.objects.all()
    #     mailings_is_published = Mailing.objects.filter(is_published=True)
    #     clients = Client.objects.values('email').distinct()

    blogs = Blog.objects.filter(is_published=True)

    # staffpersons = StaffPerson.objects.filter(is_active=True).order_by() if StaffPerson.objects.filter(
    #     is_active=True).exists() else None
    # audiences = Audience.objects.filter(is_active=True) if Audience.objects.filter(is_active=True).exists() else None
    # students = Student.objects.filter(is_active=True).order_by() if Student.objects.filter(
    #     is_active=True).exists() else None
    # groupstudents = GroupStudents.objects.filter(is_active=True).order_by() if GroupStudents.objects.filter(
    #     is_active=True).exists() else None
    # disciplines = Discipline.objects.filter(is_active=True).order_by() if Discipline.objects.filter(
    #     is_active=True).exists() else None

    context = {
        'blog_list': blogs.order_by('?')[:3],
        'blog_all': blogs.order_by('?'),
        # 'staffpersons': staffpersons,
        # 'audiences': audiences,
        # 'students': students,
        # 'groupstudents': groupstudents,
        # 'disciplines': disciplines,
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
        queryset_db = Lesson.objects.filter(date_lesson__month=month)
        auth_user = self.request.user
        # print(auth_user.groups.values_list('name',flat = True))

        if queryset_db:
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=True)
        else:
            context = get_content_else(auth_user, context, month, year)
        return context


class LessonCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание урока """
    model = Lesson
    form_class = LessonFormCreate
    permission_required = 'mailing.add_lesson'
    # success_url = reverse_lazy('mailing:creation_report',)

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
    permission_required = 'mailing.change_lesson'
    form_class = LessonFormUpdate

    def get_success_url(self):
        """ Выбираем куда идем далее """
        # if ReportLesson.objects.filter(lesson=self.object).exists():
        #     return reverse_lazy('mailing:creation_report', )

        student_list = self.object.student.all()
        group_list = self.object.groupstudents.all()
        staffperson = self.object.staffPerson
        price = self.object.price
        lesson = self.objectlesson = self.object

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
        if Lesson.objects.filter(date_lesson__month=month, staffPerson=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, staffPerson=object_content)
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year)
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
            return StaffPerson.objects.filter()
        return StaffPerson.objects.filter(is_active=True)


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
    template_name = 'mailing/staff_form.html'
    permission_required = 'mailing.change_staffperson'
    form_class = UserProfileForm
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
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form, formset=formset))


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
        if Lesson.objects.filter(date_lesson__month=month, discipline=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, discipline=object_content)
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=True)
        else:
            context = get_content_else(auth_user, context, month, year)
        return context


class DiscipListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех дисциплин. """
    model = Discipline
    permission_required = 'mailing.view_discipline'
    template_name = 'mailing/discip_list.html'


class DiscipDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей дисциплин """
    model = Discipline
    permission_required = 'mailing.view_discipline'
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
        if Lesson.objects.filter(date_lesson__month=month, audience=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, audience=object_content)
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year)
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
        if Lesson.objects.filter(date_lesson__month=month, student=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, student=object_content)
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year)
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
            return Student.objects.filter()
        return Student.objects.filter(is_active=True)


class StudDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей ученика """
    model = Student
    permission_required = 'mailing.view_student'
    template_name = 'mailing/stud_detail.html'

    def get_context_data(self, *args, **kwargs):
        """ Считаем баланс """
        user = self.object.name

        get_balance(user)

        return super().get_context_data(*args, **kwargs)


class StudUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных учащегося """
    model = User
    permission_required = 'mailing.change_student'
    template_name = 'mailing/stud_form.html'
    form_class = UserProfileForm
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
        """ Выводим в одном окне две формы моделей StaffPerson и User """
        context_data = self.get_context_data()
        formset = context_data['formset']
        if form.is_valid() and formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form, formset=formset))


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
        if Lesson.objects.filter(date_lesson__month=month, groupstudents=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, groupstudents=object_content)
            context = get_content_if(auth_user, context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(auth_user, context, month, year)
        return context


class GroupListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех групп. """
    model = GroupStudents
    permission_required = 'mailing.view_groupstudents'
    template_name = 'mailing/group_list.html'


class GroupDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер деталей групп. """
    model = GroupStudents
    permission_required = 'mailing.view_groupstudents'
    template_name = 'mailing/group_detail.html'

    # TODO: Добавить отображение списка состава группы


class GroupUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления данных групп. """
    model = GroupStudents
    permission_required = 'mailing.change_groupstudents'
    template_name = 'mailing/group_form.html'
    form_class = GroupForm
    success_url = reverse_lazy('mailing:group_list', )

    # TODO: Добавить отображение списка состава группы
    # TODO: Баг!!! При добавлении учащегося в группу, нужно проверять все уроки, что бы не было одновременных уроков этого ученика и этой группы


class GroupCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Создание группы """
    model = GroupStudents
    permission_required = 'mailing.add_groupstudents'
    form_class = GroupForm
    template_name = 'mailing/group_form.html'
    success_url = reverse_lazy('mailing:group_list',)


#######################################################


class DateScheduleListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = DateSchedule
    permission_required = 'mailing.view_dateschedule'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для расписания """
        context = super().get_context_data(**kwargs)

        auth_user = self.request.user
        _, disabled_true, _ = perms_user_validate(auth_user)

        audience_db = Audience.objects.all() if Audience.objects.all().exists() else []
        if self.request.GET.get('datepicker'):
            date_form = self.request.GET.get('datepicker')
            date_form = date_form.replace(' ', '.')
            if date_form == '' or date_form == "Время":
                day_slot = datetime.now()
            else:
                day_slot = datetime.strptime(date_form, '%d.%m.%Y')
            context['date_for_date'] = day_slot
            day_slot = day_slot.date()
            context['head_table'] = ['Кабинет', 'Время']
            context['time_slot'] = []
            for time_slots in CHOICES_TIME_LESSON:
                time_slot = time_slots[1]
                if time_slot == '------':
                    continue
                context['head_table'].append(time_slot)
            if Lesson.objects.filter(date_lesson=day_slot).exists():
                lesson_in_date_timeslot = Lesson.objects.filter(date_lesson=day_slot)
                for audience_slot in audience_db:
                    temp_list = [audience_slot.name]
                    if len(temp_list) == 1:
                        temp_list.append(f'<p style="width:100px;">Дисциплина\nПреподаватель\nУченик</p>')
                    for time_slots in CHOICES_TIME_LESSON:
                        time_slot = time_slots[1]
                        if time_slot == '------':
                            continue
                        if lesson_in_date_timeslot.filter(time_lesson=time_slot, audience=audience_slot).exists():
                            lesson = lesson_in_date_timeslot.filter(time_lesson=time_slot, audience=audience_slot)[0]   # TODO: добавить проверку, что всего один урок

                            color_type = 'outline-' if lesson.is_active else ''
                            if lesson.audience:
                                color = lesson.audience.color
                                text_color = 'color: black;' if lesson.audience.color == 'light' else ''
                            else:
                                text_color = ''
                                color = 'dark'

                            student_group_list = get_student_group_list(lesson)
                            staff_person = get_staff_person(lesson)

                            add_lesson, disabled_true, change_disabled_true = perms_user_validate(auth_user, lesson)

                            slot = f'<a style="{text_color}height:;width:80px" type="button" class="btn btn-sm btn-{color_type}{color} {change_disabled_true}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}<br>{staff_person[:7]}<br>{student_group_list[:7]}</a>'
                            # slot = f'<a {STYLE_BTN} type="button" class="btn btn-{color} btn-sm" href="/lesson/{lesson.pk}/">{lesson}<br>{lesson.staffPerson}</a>'
                            temp_list.append(slot)
                        else:
                            discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, None, None, None, None, None, None
                            temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
                    context['time_slot'].append(temp_list)

            else:
                for audience_slot in audience_db:
                    temp_list = [audience_slot.name]
                    if len(temp_list) == 1:
                        temp_list.append('Дисциплина\nПреподаватель\nУченик')
                    for time_slots in CHOICES_TIME_LESSON:
                        time_slot = time_slots[1]
                        if time_slot == '------':
                            continue

                        _, disabled_true, _ = perms_user_validate(auth_user)

                        discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, None, None, None, None, None, None
                        temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info {disabled_true}" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
                    context['time_slot'].append(temp_list)
        return context
