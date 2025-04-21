from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView

from balance.forms import BalanceCreateStudentForm, BalanceUpdateForm, BalanceCreateStaffForm, ConfigSchoolUpdateForm
from balance.models import Balance, ConfigSchool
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
    paginate_by = 10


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

