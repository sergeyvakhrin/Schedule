import datetime

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q, Sum
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView, DetailView
from urllib3 import HTTPResponse

from balance.forms import BalanceCreateStudentForm, BalanceUpdateForm, BalanceCreateStaffForm, ConfigSchoolUpdateForm, \
    SubscriptionUpdateForm, SubscriptionCreateForm, OpenShiftCloseCreateForm, OpenShiftOpenCreateForm
from balance.models import Balance, ConfigSchool, Subscription, OpenShift, TYPE_AMOUNT, CashRegister
import secrets

from balance.services import add_admixture, update_balance, update_balance_when_update_subscription, \
    new_distribution_subscription, distribution_subscription, shift_validate, get_date, balance_save, \
    cash_register_save, update_cash_register_when_update_subscription, update_cash_register_when_update_balance, \
    get_balance_smsaero
from mailing.models import Lesson, Discipline, StaffPerson, Student
from mailing.services import get_month_year
from users.models import CHOICES_USER, User


class BalanceStudentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания прихода денег """
    model = Balance
    form_class = BalanceCreateStudentForm
    permission_required = 'balance.add_balance'
    template_name = 'balance/balance_stud_form.html'
    # success_url = reverse_lazy('balance:balance_list')

    def form_valid(self, form):
        """ Установка даты и времени """
        obj_form = form.save()
        obj_form.date_lesson = datetime.datetime.now().date()
        obj_form.time_lesson = datetime.datetime.now().time()
        obj_form.save()

        return super().form_valid(form)

    def get_success_url(self):
        """ Сохраняем в кассовую модель """
        balance_obj = self.object

        CashRegister.objects.create(
            date_lesson=balance_obj.date_lesson,
            time_lesson=balance_obj.time_lesson,
            event='Внесение',
            user=balance_obj.user,
            type_amount=balance_obj.type_amount,
            amount=balance_obj.amount,
            balance=balance_obj
        )

        return reverse_lazy('balance:balance_list')



class BalanceStaffCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания расхода денег """
    model = Balance
    form_class = BalanceCreateStaffForm
    permission_required = 'balance.add_balance'
    template_name = 'balance/balance_staff_form.html'
    success_url = reverse_lazy('balance:balance_list')

    def form_valid(self, form):
        """ Установка даты и времени """
        obj_form = form.save()
        obj_form.date_lesson = datetime.datetime.now().date()
        obj_form.time_lesson = datetime.datetime.now().time()
        obj_form.save()

        return super().form_valid(form)

    def get_success_url(self):
        """ Сохраняем в кассовую модель """
        balance_obj = self.object

        CashRegister.objects.create(
            date_lesson=balance_obj.date_lesson,
            time_lesson=balance_obj.time_lesson,
            event='Выплата',
            user=balance_obj.user,
            type_amount=balance_obj.type_amount,
            amount=balance_obj.amount,
            balance=balance_obj
        )

        return reverse_lazy('balance:balance_list')


class BalanceListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода списка всех внесений денег """
    model = Balance
    permission_required = 'balance.view_balance'
    # paginate_by = 10

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        date_start = get_date(self.request.GET.get('datepicker1'))
        if self.request.GET.get('datepicker1') == '':
            date_start = datetime.datetime.now().date()
        date_stop = get_date(self.request.GET.get('datepicker2'))
        if self.request.GET.get('datepicker2') == '':
            date_start = datetime.datetime.now().date()
        if date_start > date_stop:
            date_stop = date_start

        context['datepicker1'] = str(date_start)
        context['datepicker2'] = str(date_stop)

        type_lesson = self.request.GET.get('type_lesson')
        if type_lesson == '1':
            interval = Balance.objects.filter(date_lesson__gte=date_start, date_lesson__lte=date_stop)
            context['select_type_lesson_all'] = True
        else:
            interval = Balance.objects.filter(date_lesson__gte=date_start, date_lesson__lte=date_stop).exclude(lesson__is_active=False)
            context['select_type_lesson_all'] = False

        type_users = [self.request.GET.get('type_users')]
        if self.request.GET.get('type_users') == 'all' or self.request.GET.get('type_users') is None:
            type_users = list(CHOICES_USER.keys())
            context['select_type_user'] = 'all'
        else:
            type_users = type_users
            context['select_type_user'] = type_users[0]

        balance_user_id = self.request.GET.get('balance_user')
        if balance_user_id == '' or balance_user_id is None:
            choices_user_pk = User.objects.all().exclude(is_superuser=True).values_list('id', flat=True)
        else:
            choices_user_pk = [int(balance_user_id)]

        filter_data = interval.filter(user__status__in=type_users, user__in=choices_user_pk)
        context['object_list'] = filter_data


        context['summa_table_all'] = context.get('object_list').aggregate(Sum('amount')).get('amount__sum')
        context['summa_table'] = context.get('object_list').filter(Q(date_lesson__gte=date_start, date_lesson__lte=date_stop, lesson__is_active=True) |
                                                                   Q(date_lesson__gte=date_start, date_lesson__lte=date_stop, lesson=None)).distinct().aggregate(Sum('amount')).get('amount__sum')
        if context['summa_table_all'] == context['summa_table']:
            context['summa_table_all'] = None

        context['users'] = User.objects.all().order_by('last_name', 'first_name')

        balance_save(filter_data)

        return context


class BalanceUserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Получаем текущий баланс конкретного юзера """
    model = Balance
    permission_required = 'balance.view_balance'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        context['object_list'] = Balance.objects.filter(Q(user_id=self.kwargs.get('pk'), lesson__is_active=True) | Q(user_id=self.kwargs.get('pk'), lesson=None))
        context['summa_table'] = context.get('object_list').filter(Q(lesson__is_active=True) | Q(lesson=None)).distinct().aggregate(Sum('amount')).get('amount__sum')

        context['users'] = User.objects.all().order_by('last_name', 'first_name')

        return context


class BalanceAllUserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Получаем полный баланс конкретного юзера """
    model = Balance
    permission_required = 'balance.view_balance'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        context['object_list'] =  Balance.objects.filter(user_id=self.kwargs.get('pk'))
        context['summa_table_all'] = context.get('object_list').aggregate(Sum('amount')).get('amount__sum')
        context['summa_table'] = context.get('object_list').filter(Q(lesson__is_active=True) | Q(lesson=None)).distinct().aggregate(Sum('amount')).get('amount__sum')

        context['users'] = User.objects.all().order_by('last_name', 'first_name')

        return context


class BalanceMonthListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода баланса объединенного по дням, месяцам и годам """
    model = Balance
    template_name = 'balance/balance_month.html'
    permission_required = 'balance.view_balance'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        context['type_balance_day'] = True

        date_start = get_date(self.request.GET.get('datepicker1'))
        if self.request.GET.get('datepicker1') == '':
            date_start = datetime.datetime.now().date()
        date_stop = get_date(self.request.GET.get('datepicker2'))
        if self.request.GET.get('datepicker2') == '':
            date_start = datetime.datetime.now().date()
        if date_start > date_stop:
            date_stop = date_start

        context['datepicker1'] = str(date_start)
        context['datepicker2'] = str(date_stop)

        type_users = [self.request.GET.get('type_users')]
        if self.request.GET.get('type_users') == 'all' or self.request.GET.get('type_users') is None:
            type_users = list(CHOICES_USER.keys())
            context['select_type_user'] = 'all'
        else:
            type_users = type_users
            context['select_type_user'] = type_users[0]

        balance_user_id = self.request.GET.get('balance_user')
        if balance_user_id == '' or balance_user_id is None:
            choices_user_pk = User.objects.all().exclude(is_superuser=True).values_list('id', flat=True)
        else:
            choices_user_pk = [int(balance_user_id)]

        interval = Balance.objects.filter(date_lesson__gte=date_start, date_lesson__lte=date_stop).exclude(lesson__is_active=False)
        temp_qs = interval.filter(user__status__in=type_users, user__in=choices_user_pk)

        type_balance = self.request.GET.get('type_balance')
        if type_balance == 'day':
            context['type_balance_day'] = True
            group_data = temp_qs.values('date_lesson', 'user').annotate(amounts=Sum('amount')).order_by('-date_lesson', 'user')
            for item in group_data:
                user_id = item.get('user')
                item['user'] = User.objects.get(pk=user_id)

        else:
            context['type_balance_day'] = False
            group_data = temp_qs.values('user').order_by('user').annotate(amounts=Sum('amount'))

            for item in group_data:
                user_id = item.get('user')
                item['user'] = User.objects.get(pk=user_id)
                item['date_lesson'] = f'{date_start.day}.{date_start.month}.{date_start.year} - {date_stop.day}.{date_stop.month}.{date_stop.year}'

        context['summa_table'] = group_data.aggregate(Sum('amounts')).get('amounts__sum')
        context['users'] = User.objects.all().order_by('last_name', 'first_name')

        context['object_list'] = group_data

        balance_save(group_data, True)

        return context


class BalanceCashRegisterListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода движения денежных средств """
    model = CashRegister
    template_name = 'balance/balance_cash_register.html'
    permission_required = 'balance.view_cashregister'

    def get_context_data(self, *, object_list=None, **kwargs):
        """ Формируем данные для передачи в шаблон """
        context = super().get_context_data(**kwargs)

        date_start = get_date(self.request.GET.get('datepicker1'))
        if self.request.GET.get('datepicker1') == '':
            date_start = datetime.datetime.now().date()
        date_stop = get_date(self.request.GET.get('datepicker2'))
        if self.request.GET.get('datepicker2') == '':
            date_start = datetime.datetime.now().date()
        if date_start > date_stop:
            date_stop = date_start

        context['datepicker1'] = str(date_start)
        context['datepicker2'] = str(date_stop)

        type_users = [self.request.GET.get('type_users')]
        if self.request.GET.get('type_users') == 'all' or self.request.GET.get('type_users') is None:
            type_users = list(CHOICES_USER.keys())
            context['select_type_user'] = 'all'
        else:
            type_users = type_users
            context['select_type_user'] = type_users[0]

        balance_user_id = self.request.GET.get('balance_user')
        if balance_user_id == '' or balance_user_id is None:
            choices_user_pk = User.objects.all().exclude(is_superuser=True).values_list('id', flat=True)
        else:
            choices_user_pk = [int(balance_user_id)]

        type_amount = [self.request.GET.get('type_amount')]
        if self.request.GET.get('type_amount') == 'all' or self.request.GET.get('type_amount') is None:
            type_amount = list(TYPE_AMOUNT.keys())
            context['select_type_amount'] = 'all'
        else:
            type_amount = type_amount
            context['select_type_amount'] = type_amount[0]

        interval = CashRegister.objects.filter(date_lesson__gte=date_start, date_lesson__lte=date_stop)
        temp_qs = interval.filter(user__status__in=type_users, user__in=choices_user_pk, type_amount__in=type_amount)

        context['summa_table'] = temp_qs.aggregate(Sum('amount')).get('amount__sum')
        context['users'] = User.objects.all().order_by('last_name', 'first_name')

        context['object_list'] = temp_qs

        cash_register_save(temp_qs)

        return context


class BalanceUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления баланса """
    model = Balance
    form_class = BalanceUpdateForm
    permission_required = 'balance.change_balance'
    success_url = reverse_lazy('balance:balance_list')

    def form_valid(self, form):
        """ Обновление записи в таблице Касса """
        obj_form = form.save()

        update_cash_register_when_update_balance(obj_form)

        return super().form_valid(form)


class BalanceDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления внесения денег """
    model = Balance
    permission_required = 'balance.delete_balance'
    success_url = reverse_lazy('balance:balance_list')

    def form_valid(self, form):
        """ Удаление записи в таблице Касса """
        obj_form = self.object

        CashRegister.objects.filter(balance=obj_form).delete()

        return super().form_valid(form)


class ConfigSchoolListView(ListView):
    """ Контроллер настроек школы """
    # model = ConfigSchool
    permission_required = 'balance.view_configschool'

    def get_queryset(self):
        """ Обновляем остаток на smsaero.ru """
        configschool = ConfigSchool.objects.first()
        if configschool:
            configschool.balance_smsaero = get_balance_smsaero()
            configschool.save()
        return ConfigSchool.objects.all()


class ConfigSchoolCreateView(CreateView):
    """  """
    model = ConfigSchool
    form_class = ConfigSchoolUpdateForm
    permission_required = 'balance.add_configschool'
    success_url = reverse_lazy('balance:configschool_list')

    def form_valid(self, form):
        """ Добавляем примесь в приватные данные """
        obj = form.save()

        add_admixture(obj)

        return super().form_valid(form)


class ConfigSchoolUpdateView(UpdateView):
    """ Контроллер обновления настроек школы """
    model = ConfigSchool
    form_class = ConfigSchoolUpdateForm
    permission_required = 'balance.change_configschool'
    success_url = reverse_lazy('balance:configschool_list')

    def form_valid(self, form):
        """ Добавляем примесь в приватные данные """
        obj = form.save()

        add_admixture(obj)

        return super().form_valid(form)


class ConfigSchoolDeleteView(DeleteView):
    """  """
    model = ConfigSchool
    permission_required = 'balance.delete_configschool'
    success_url = reverse_lazy('balance:configschool_list')


#############################################################################


class SubscriptionListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех абонементов """
    model = Subscription
    permission_required = 'balance.view_subscription'
    template_name = 'balance/subscription_list.html'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        auth_user = self.request.user
        if auth_user.status == 'student':
            student = auth_user.student
            return Subscription.objects.filter(student=student).order_by('-is_active')
        return Subscription.objects.all().order_by('-is_active')


class SubscriptionIsActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод не использованных абонементов """
    model = Subscription
    permission_required = 'balance.view_subscription'
    template_name = 'balance/subscription_list.html'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        auth_user = self.request.user
        if auth_user.status == 'student':
            student = auth_user.student
            return Subscription.objects.filter(student=student, is_active=False)
        return Subscription.objects.filter(is_active=False)


class SubscriptionNotActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Вывод использованных абонементов """
    model = Subscription
    permission_required = 'balance.view_subscription'
    template_name = 'balance/subscription_list.html'

    def get_queryset(self):
        """ Сортируем по полю is_active """
        auth_user = self.request.user
        if auth_user.status == 'student':
            student = auth_user.student
            return Subscription.objects.filter(student=student, is_active=True)
        return Subscription.objects.filter(is_active=True)


class SubscriptionDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер показать детали абонемента """
    model = Subscription
    permission_required = 'balance.view_subscription'


class SubscriptionCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания абонементов """
    model = Subscription
    form_class = SubscriptionCreateForm
    permission_required = 'balance.add_subscription'
    template_name = 'balance/subscription_form.html'
    # success_url = reverse_lazy('balance:subscription_list_is_active', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SubscriptionCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def get_success_url(self):
        """ Начисляем преподавателю сразу при покупке абонемента """
        subscription = self.object

        CashRegister.objects.create(
            date_lesson=subscription.date_bay,
            time_lesson=datetime.datetime.now().time(),
            event='Покупка абонемента',
            user=subscription.student.name,
            type_amount=subscription.type_amount,
            amount=subscription.price,
            subscription=subscription
        )

        amount = subscription.price * subscription.staff.salary / 100
        Balance.objects.create(user=subscription.staff.name, amount=amount, subscription=subscription, payroll=True, date_lesson=subscription.date_bay, time_lesson=datetime.datetime.now().time())

        distribution_subscription(subscription)

        # return reverse_lazy('balance:subscription_list_is_active')
        return reverse_lazy('balance:subscription_detail', kwargs={'pk': subscription.pk})


class SubscriptionUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер изменения абонементов """
    model = Subscription
    form_class = SubscriptionUpdateForm
    permission_required = 'balance.change_subscription'
    template_name = 'balance/subscription_form.html'
    success_url = reverse_lazy('balance:subscription_list_is_active', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SubscriptionUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        """ Обновляем начисление преподавателю за абонемент """
        subscription = form.save()

        balance_to_update = Balance.objects.filter(subscription=subscription, payroll=True).first().delete()
        if balance_to_update:
            amount = subscription.price * subscription.staff.salary / 100
            Balance.objects.create(user=subscription.staff.name, amount=amount, subscription=subscription, payroll=True, date_lesson=subscription.date_bay, time_lesson=datetime.datetime.now().time())

        update_balance_when_update_subscription(subscription)

        update_cash_register_when_update_subscription(subscription)

        return super().form_valid(form)


class SubscriptionDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления абонементов """
    model = Subscription
    permission_required = 'balance.delete_subscription'
    success_url = reverse_lazy('balance:subscription_list_is_active', )

    def get_success_url(self):
        """ Изменяем данные в балансе при удалении Абонемента """
        subscription = self.object
        subscription.for_delete = True
        subscription.save()

        CashRegister.objects.filter(subscription=subscription).delete()

        # Удаляем начисление учителю за абонемент
        balance_to_delete = Balance.objects.filter(subscription=subscription, payroll=True).first()
        if balance_to_delete:
            balance_to_delete.delete()

        # Пересоздаем балансы учеников
        lessons_balance_to_update = update_balance_when_update_subscription(subscription)

        # Дополнительно пересоздаем балансы, так как последний удаленный абонемент оставляет Нули - Костыль
        if lessons_balance_to_update:
            for lesson in lessons_balance_to_update:
                print(lesson)
                student_list = lesson.student.all()
                group_list = lesson.groupstudents.all()
                staffperson = lesson.staffPerson
                price = lesson.price

                update_balance(lesson, student_list, group_list, staffperson, price)

        return reverse_lazy('balance:subscription_list_is_active')


##################################################################################


class OpenShiftListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер отображения всех записей таблицы OpenShift """
    model = OpenShift
    permission_required = 'balance.view_openshift'


class OpenShiftOpenCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания события открытия/закрытия смены """
    model = OpenShift
    form_class = OpenShiftOpenCreateForm
    template_name = 'balance/openshiftopen_form.html'
    permission_required = 'balance.add_openshift'
    success_url = reverse_lazy('mailing:home', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(OpenShiftOpenCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class OpenShiftCloseCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания события открытия/закрытия смены """
    model = OpenShift
    form_class = OpenShiftCloseCreateForm
    template_name = 'balance/openshiftclose_form.html'
    permission_required = 'balance.add_openshift'
    success_url = reverse_lazy('mailing:home', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(OpenShiftCloseCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class OpenShiftUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления записей в таблице открытия/закрытия смены """
    model = OpenShift
    form_class = OpenShiftCloseCreateForm
    permission_required = 'balance.change_openshift'
    template_name = 'balance/openshift_form.html'
    success_url = reverse_lazy('balance:openshift_list', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(OpenShiftUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs
