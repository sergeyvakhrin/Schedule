from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView, DetailView

from balance.forms import BalanceCreateStudentForm, BalanceUpdateForm, BalanceCreateStaffForm, ConfigSchoolUpdateForm, \
    SubscriptionUpdateForm, SubscriptionCreateForm
from balance.models import Balance, ConfigSchool, Subscription
import secrets

from balance.services import add_admixture


class BalanceStudentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания прихода денег """
    model = Balance
    permission_required = 'balance.add_balance'
    form_class = BalanceCreateStudentForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceStaffCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания расхода денег """
    model = Balance
    permission_required = 'balance.add_balance'
    form_class = BalanceCreateStaffForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода списка всех внесений денег """
    model = Balance
    permission_required = 'balance.view_balance'
    # paginate_by = 10


class BalanceUserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Получаем текущий баланс конкретного юзера """
    model = Balance
    permission_required = 'balance.view_balance'

    def get_queryset(self):
        """ Фильтруем запрос """
        return Balance.objects.filter(Q(user_id=self.kwargs.get('pk'), lesson__is_active=True) | Q(user_id=self.kwargs.get('pk'), lesson=None))


class BalanceAllUserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Получаем полный баланс конкретного юзера """
    model = Balance
    permission_required = 'balance.view_balance'

    def get_queryset(self):
        """ Фильтруем запрос """
        return Balance.objects.filter(user_id=self.kwargs.get('pk'))


class BalanceUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """ Контроллер обновления баланса """
    model = Balance
    permission_required = 'balance.change_balance'
    form_class = BalanceUpdateForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления внесения денег """
    model = Balance
    permission_required = 'balance.delete_balance'
    success_url = reverse_lazy('balance:balance_list')


class ConfigSchoolListView(ListView):
    """ Контроллер настроек школы """
    model = ConfigSchool
    permission_required = 'balance.view_configschool'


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


class SubscriptionCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания абонементов """
    model = Subscription
    form_class = SubscriptionCreateForm
    permission_required = 'balance.add_subscription'
    template_name = 'balance/subscription_form.html'
    success_url = reverse_lazy('balance:subscription_list_is_active', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SubscriptionCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class SubscriptionDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """ Контроллер показать детали абонемента """
    model = Subscription
    permission_required = 'balance.view_subscription'


class SubscriptionDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления абонементов """
    model = Subscription
    permission_required = 'balance.delete_subscription'
    success_url = reverse_lazy('balance:subscription_list_is_active', )



