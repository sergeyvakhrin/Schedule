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
from balance.services import create_balance, update_balance, delete_balance
from blog.models import Blog
from config import settings
from mailing.forms import LessonFormCreate, LessonFormUpdate, StaffForm, StudForm, GroupForm, DiscipForm, AudienForm, \
    ReportLessonForm
from mailing.models import Lesson, StaffPerson, Discipline, Audience, GroupStudents, Student, DateSchedule, \
    CHOICES_TIME_LESSON, ReportLesson
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from mailing.services import get_month_year, get_content_if, get_content_else, get_head_get_context_data, \
    get_student_group_list, get_staff_person, create_period_lesson, lesson_report_delete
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
        # 'staffpersons': staffpersons,
        # 'audiences': audiences,
        # 'students': students,
        # 'groupstudents': groupstudents,
        # 'disciplines': disciplines,
        }
    return render(request, 'mailing/home.html', context)


class LessonListView(ListView):
    """ Вывод всех уроков """
    model = Lesson

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)
        object_content = ''
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        queryset_db = Lesson.objects.filter(date_lesson__month=month)
        if queryset_db:
            context = get_content_if(context, month, year, queryset_db, btn_add=True)
        else:
            context = get_content_else(context, month, year)
        return context


    # def dispatch(self, request, *args, **kwargs):
    #     """ Для запуска бизнес логики """
    #     create_slots()
    #     return super().dispatch(request, *args, **kwargs)


class LessonCreateView(CreateView):
    """ Создание урока """
    model = Lesson
    form_class = LessonFormCreate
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


class LessonReportCreateView(CreateView):
    """ Создание урока из отчета созданных уроков """
    model = Lesson
    form_class = LessonFormCreate
    success_url = reverse_lazy('mailing:lesson_create_report',)

    # TODO реализовать def get_queryset передача в форму доступных слотов времени

    def get_form_kwargs(self):
        """ Передаем request в forms """
        kwargs = super(LessonReportCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class ReportLessonListView(ListView):
    """ Вывод отчета о создании уроков """
    model = ReportLesson

    def get_queryset(self):
        """ Сортируем по дате и времени """
        return ReportLesson.objects.all().order_by('date_lesson', 'time_lesson')



class ReportLessonDetailView(DetailView):
    """ Контроллер для просмотра периодических уроков """
    model = ReportLesson


class ReportLessonUpdateView(UpdateView):
    """ Контроллер изменения периодических уроков """
    model = ReportLesson
    form_class = ReportLessonForm
    success_url = reverse_lazy('mailing:creation_report', )

    def form_valid(self, form):
        """ Находим урок в модели Lesson и обновляем """
        if self.object.lesson:
            lesson = self.object.lesson


        return super().form_valid(form)


class ReportLessonDeleteView(DeleteView):
    """ Контроллер удаления периодического урока """
    model = ReportLesson
    success_url = reverse_lazy('mailing:creation_report', )

    def form_valid(self, form):
        """ Находим урок в модели Lesson и удаляем """
        self.object.lesson.delete()
        return super().form_valid(form)


class ReportLessonDeleteListView(ListView):
    """ Контроллер отмены создания периодических уроков """
    model = ReportLesson

    def dispatch(self, request, *args, **kwargs):
        """ Вызываем функцию удаления созданных периодических уроков """
        lesson_report_delete()
        return super().dispatch(request, *args, **kwargs)


class LessonDetailView(DetailView):
    """ Просмотр урока """
    model = Lesson


class LessonUpdateView(UpdateView):
    """ Изменение урока """
    model = Lesson
    form_class = LessonFormUpdate

    def get_success_url(self):
        """ Выбираем куда идем далее """
        if ReportLesson.objects.filter(lesson=self.object).exists():
            return reverse_lazy('mailing:creation_report', )

        student_list = self.object.student.all()
        group_list = self.object.groupstudents.all()
        staffperson = self.object.staffPerson
        price = self.object.price
        lesson = self.objectlesson = self.object

        update_balance(lesson, student_list, group_list, staffperson, price)

        return reverse_lazy('mailing:lesson_schedule', )


class LessonDeleteView(DeleteView):
    """ Удаление урока """
    model = Lesson

    # TODO: добавить запрет удаления. Переводить в is_active = False

    def get_success_url(self):
        """ Выбираем куда идем далее """
        lesson = self.object
        delete_balance(lesson)
        return reverse_lazy('mailing:lesson_schedule', )


########################################################


class StaffPersonListView(ListView):
    """ Вывод уроков в расписание преподавателя """
    model = StaffPerson

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        if Lesson.objects.filter(date_lesson__month=month, staffPerson=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, staffPerson=object_content)
            context = get_content_if(context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(context, month, year)
        return context


class StaffListView(ListView):
    """ Контроллер отображения всех работников. """
    model = StaffPerson
    template_name = 'mailing/staff_list.html'


class StaffDetailView(DetailView):
    """ Контроллер деталей работников """
    model = StaffPerson
    template_name = 'mailing/staff_detail.html'


class StaffUpdateView(UpdateView):
    """ Контроллер обновления работника """
    model = User
    template_name = 'mailing/staff_form.html'
    form_class = UserProfileForm
    success_url = reverse_lazy('mailing:staff_list', )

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


class DisciplinesListView(ListView):
    model = Discipline
    template_name = 'mailing/discipline_list.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        if Lesson.objects.filter(date_lesson__month=month, discipline=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, discipline=object_content)
            context = get_content_if(context, month, year, queryset_db, btn_add=True)
        else:
            context = get_content_else(context, month, year)
        return context


class DiscipListView(ListView):
    """ Контроллер вывода всех дисциплин. """
    model = Discipline
    template_name = 'mailing/discip_list.html'


class DiscipDetailView(DetailView):
    """ Контроллер деталей дисциплин """
    model = Discipline
    template_name = 'mailing/discip_detail.html'

    # TODO: Добавить в вывод формы список преподавателей дисциплины


class DiscipUpdateView(UpdateView):
    """ Контроллер обновления данных дисциплин """
    model = Discipline
    template_name = 'mailing/discip_form.html'
    form_class = DiscipForm
    success_url = reverse_lazy('mailing:discip_list', )


class DiscipCreateView(CreateView):
    """ Создание дисциплины """
    model = Discipline
    form_class = DiscipForm
    template_name = 'mailing/discip_form.html'
    success_url = reverse_lazy('mailing:discip_list',)


#######################################################


class AudienceListView(ListView):
    model = Audience

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        if Lesson.objects.filter(date_lesson__month=month, audience=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, audience=object_content)
            context = get_content_if(context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(context, month, year)
        return context


class AudienListView(ListView):
    """ Контроллер вывода всех аудиторий. """
    model = Audience
    template_name = 'mailing/audien_list.html'


class AudienDetailView(DetailView):
    """ Контроллер деталей аудиторий """
    model = Audience
    template_name = 'mailing/audien_detail.html'

    # TODO: Добавить в вывод формы список преподавателей дисциплины


class AudienUpdateView(UpdateView):
    """ Контроллер обновления данных аудиторий """
    model = Audience
    template_name = 'mailing/audien_form.html'
    form_class = AudienForm
    success_url = reverse_lazy('mailing:audien_list', )


class AudienCreateView(CreateView):
    """ Создание аудитории """
    model = Audience
    form_class = AudienForm
    template_name = 'mailing/audien_form.html'
    success_url = reverse_lazy('mailing:audien_list',)


#######################################################


class StudentListView(ListView):
    model = Student

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        if Lesson.objects.filter(date_lesson__month=month, student=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, student=object_content)
            context = get_content_if(context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(context, month, year)
        return context


class StudListView(ListView):
    """ Контроллер вывода всех учащихся. """
    model = Student
    template_name = 'mailing/stud_list.html'

    # def get_queryset(self):
    #     """ Пересчитываем балансы учащихся. """
    #     queryset = super().get_queryset()
    #     return queryset


class StudDetailView(DetailView):
    """ Контроллер деталей ученика """
    model = Student
    template_name = 'mailing/stud_detail.html'

    # def get_context_data(self, *args, **kwargs):  # TODO: это работать не будет так как, состав группы может поменяться, и динамически пересчитается баланс всех участников группы
    #     """ Считаем стоимость пройденных уроков и минусуем user.cash_balance """
    #     context_data = super().get_context_data(*args, **kwargs)
    #     sum = 0
    #     student = context_data['object']
    #     user = student.name
    #
    #     # Получаем все уроки учащегося
    #     lesson_user = Lesson.objects.filter(student=student)
    #     lesson_user_sum = lesson_user.aggregate(Sum('price'))['amount__sum']
    #     print(lesson_user_sum)
    #
    #     # group_user_list = user.group_users.all()
    #     # print(group_user_list.count())
    #
    #     # Получаем все группы в которых состоит учащийся
    #     group_user_list = GroupStudents.objects.filter(users__pk=user.pk)
    #
    #     # Получаем все уроки групп, в которых состоит учащийся
    #     lesson_group_user = Lesson.objects.filter(groupstudents__pk__in=group_user_list.values_list('id', flat=True))
    #     lesson_group_user_sum = lesson_group_user
    #
    #     # Получаем все оплаты от учащегося
    #     amount_user = Balance.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum']
    #
    #     return context_data



class StudUpdateView(UpdateView):
    """ Контроллер обновления данных учащегося """
    model = User
    template_name = 'mailing/stud_form.html'
    form_class = UserProfileForm
    success_url = reverse_lazy('mailing:stud_list', )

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


class GroupStudentsListView(ListView):
    """ Контроллер вывода расписания по группам. """
    model = GroupStudents
    template_name = 'mailing/groupstudents_list.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        object_content = self.object_list.get(pk=self.kwargs.get('pk'))
        context, month, year = get_head_get_context_data(self, context, object_content)
        # Формируем строки таблицы по временнЫм слотам.
        if Lesson.objects.filter(date_lesson__month=month, groupstudents=object_content).exists():
            queryset_db = Lesson.objects.filter(date_lesson__month=month, groupstudents=object_content)
            context = get_content_if(context, month, year, queryset_db, btn_add=False)
        else:
            context = get_content_else(context, month, year)
        return context


class GroupListView(ListView):
    """ Контроллер вывода всех групп. """
    model = GroupStudents
    template_name = 'mailing/group_list.html'


class GroupDetailView(DetailView):
    """ Контроллер деталей групп. """
    model = GroupStudents
    template_name = 'mailing/group_detail.html'

    # TODO: Добавить отображение списка состава группы


class GroupUpdateView(UpdateView):
    """ Контроллер обновления данных групп. """
    model = GroupStudents
    template_name = 'mailing/group_form.html'
    form_class = GroupForm
    success_url = reverse_lazy('mailing:group_list', )

    # TODO: Добавить отображение списка состава группы
    # TODO: Баг!!! При добавлении учащегося в группу, нужно проверять все уроки, что бы не было одновременных уроков этого ученика и этой группы


class GroupCreateView(CreateView):
    """ Создание группы """
    model = GroupStudents
    form_class = GroupForm
    template_name = 'mailing/group_form.html'
    success_url = reverse_lazy('mailing:group_list',)




#######################################################


class DateScheduleListView(ListView):
    model = DateSchedule

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для расписания """
        context = super().get_context_data(**kwargs)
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
                            color = lesson.audience.color if lesson.audience else 'dark'
                            student_group_list = get_student_group_list(lesson)
                            staff_person = get_staff_person(lesson)
                            slot = f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-{color}" href="/lesson/{lesson.pk}/">{lesson.discipline.name[:8]}<br>{staff_person[:7]}<br>{student_group_list[:7]}</a>'
                            # slot = f'<a {STYLE_BTN} type="button" class="btn btn-{color} btn-sm" href="/lesson/{lesson.pk}/">{lesson}<br>{lesson.staffPerson}</a>'
                            temp_list.append(slot)
                        else:
                            discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, None, None, None, None, None, None
                            temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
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
                        discipline, description, staffPerson, audience, student, groupstudents, price, is_active = None, None, None, None, None, None, None, None
                        temp_list.append(f'<a style="height:;width:80px" type="button" class="btn btn-sm btn-outline-info" href="/lesson/create/?{day_slot}?{time_slot}:00?{discipline}?{description}?{staffPerson}?{audience}?{student}?{groupstudents}?{price}?{is_active}">Пусто</a>')
                    context['time_slot'].append(temp_list)
        return context

#######################################################







# class MailingListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
#     model = Mailing
#     permission_required = 'mailing.view_mailing'

    # def get_context_data(self, **kwargs):
    #     blogs = Blog.objects.filter(is_published=True).order_by('?')[:3]
    #     mailings = Mailing.objects.all()
    #     mailings_is_published = Mailing.objects.filter(is_published=True)
    #     clients = Client.objects.values('email').distinct()
    #     context = super(MailingListView, self).get_context_data(**kwargs)
    #     context['blog_list'] = blogs
    #     context['mailings_list'] = mailings
    #     context['mailings_is_published'] = mailings_is_published
    #     context['clients_list'] = clients
    #     return context


# class MailingCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
#     model = Mailing
#     form_class = MailingForm
#     permission_required = 'mailing.add_mailing'
#     success_url = reverse_lazy('mailing:mailing_list',)
#
#     def form_valid(self, form):
#         # Присваиваем объекту Рассылка в поле owner владельца автоматически
#         # mailing = form.save()
#         # user = self.request.user
#         # mailing.owner = user
#         # mailing.save()
#         form.instance.owner = self.request.user  # так исключается одно обращение к базе
#         return super().form_valid(form)
#
#     def get_form_kwargs(self):
#         """ Получаем доступ к queryset для фильтрации ManyToMany выводимых данных в форму создания рассылки списка клиентов client_lict
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         kwargs = super(MailingCreateView, self).get_form_kwargs()
#         kwargs['request'] = self.request
#         return kwargs
#
#
# class MailingUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
#     model = Mailing
#     form_class = MailingForm
#     permission_required = 'mailing.change_mailing'
#     success_url = reverse_lazy('mailing:mailing_list', )
#
#     def get_form_class(self):
#         user = self.request.user
#         if user == self.object.owner or user.is_superuser:
#             return MailingForm
#         if user.has_perm('mailing.Can_is_published'):
#             return MailingManagerForm
#         raise PermissionDenied
#
#     def get_form_kwargs(self):
#         kwargs = super(MailingUpdateView, self).get_form_kwargs()
#         kwargs['request'] = self.request
#         return kwargs
#
#
# class MailingDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
#     model = Mailing
#     permission_required = 'mailing.delete_mailing'
#     success_url = reverse_lazy('mailing:mailing_list')
#
#
# class MailingDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
#     model = Mailing
#     permission_required = 'mailing.view_mailing'

###################################################

# class MessageListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
#     model = Message
#     permission_required = 'mailing.view_message'
#
#
# class MessageCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
#     model = Message
#     form_class = MessageForm
#     permission_required = 'mailing.add_message'
#     success_url = reverse_lazy('mailing:message_list',)
#
#     def form_valid(self, form):
#         # message = form.save()
#         # user = self.request.user
#         # message.owner = user
#         # message.save()
#         form.instance.owner = self.request.user  # так исключается одно обращение к базе
#         return super().form_valid(form)
#
#
# class MessageUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
#     model = Message
#     form_class = MessageForm
#     permission_required = 'mailing.change_message'
#
#     # Для вывода двух форм одновременно
#     # def get_context_data(self, *args, **kwargs):
#     #     context_data = super().get_context_data(*args, **kwargs)
#     #     MessageFormset = inlineformset_factory(Message, Mailing, MailingForm, extra=1)
#     #     if self.request.method == "POST":
#     #         context_data['formset'] = MessageFormset(self.request.POST, instance=self.object)
#     #     else:
#     #         context_data['formset'] = MessageFormset()
#     #     return context_data
#     #
#     # def form_valid(self, form):
#     #     context_data = self.get_context_data()
#     #     formset = context_data['formset']
#     #     if form.is_valid() and formset.is_valid():
#     #         self.object = form.save()
#     #         formset.instance = self.object
#     #         formset.save()
#     #         return super().form_valid(form)
#     #     else:
#     #         return self.render_to_response(self.get_context_data(form=form, formset=formset))
#
#     def get_success_url(self):
#         return reverse('mailing:message_detail', args=[self.kwargs.get('pk')])
#
#
# class MessageDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
#     model = Message
#     permission_required = 'mailing.delete_message'
#     success_url = reverse_lazy('mailing:message_list')
#
#
# class MessageDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
#     model = Message
#     permission_required = 'mailing.view_message'
#
# ###########################################
#
# class ClientListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
#     model = Client
#     permission_required = 'mailing.view_client'
#
#
# class ClientCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
#     model = Client
#     form_class = ClientForm
#     permission_required = 'mailing.add_client'
#     success_url = reverse_lazy('mailing:client_list',)
#
#     def form_valid(self, form):
#         # client = form.save()
#         # user = self.request.user
#         # client.owner = user
#         # client.save()
#         form.instance.owner = self.request.user  # так исключается одно обращение к базе
#         return super().form_valid(form)
#
#     def get_form_kwargs(self):
#         """ Получаем доступ к queryset для фильтрации выводимых данных в форму
#         Метод для проверки уникальности почт в списке клиентов у пользователя
#         https://medium.com/analytics-vidhya/django-how-to-pass-the-user-object-into-form-classes-ee322f02948c"""
#         kwargs = super(ClientCreateView, self).get_form_kwargs()
#         kwargs['request'] = self.request
#         return kwargs
#
#
# class ClientUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
#     model = Client
#     form_class = ClientForm
#     permission_required = 'mailing.change_client'
#     success_url = reverse_lazy('mailing:client_list', )
#
#     def get_form_kwargs(self):
#         kwargs = super(ClientUpdateView, self).get_form_kwargs()
#         kwargs['request'] = self.request
#         return kwargs
#
#
# class ClientDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
#     model = Client
#     permission_required = 'mailing.delete_client'
#     success_url = reverse_lazy('mailing:client_list')
#
#
# class ClientDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
#     model = Client
#     permission_required = 'mailing.view_client'
#
# ###########################################
#
# class AttemptListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
#     model = Attempt
#     permission_required = 'mailing.view_attempt'
#
#
# class AttemptDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
#     model = Attempt
#     permission_required = 'mailing.view_attempt'
#
#
# class AttemptCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
#     model = Attempt
#     permission_required = 'mailing.create_attempt'
#
#     def form_valid(self, form):
#         # attempt = form.save()
#         # user = self.request.user
#         # attempt.owner = user
#         # attempt.save()
#         form.instance.owner = self.request.user  # так исключается одно обращение к базе
#         return super().form_valid(form)
