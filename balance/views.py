from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView

from balance.forms import BalanceCreateStudentForm, BalanceUpdateForm, BalanceCreateStaffForm
from balance.models import Balance


class BalanceStudentCreateView(CreateView):
    """ Контроллер создания прихода денег """
    model = Balance
    form_class = BalanceCreateStudentForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceStaffCreateView(CreateView):
    """ Контроллер создания расхода денег """
    model = Balance
    form_class = BalanceCreateStaffForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceListView(ListView):
    """ Контроллер вывода списка всех внесений денег """
    model = Balance


class BalanceUserListView(ListView):
    """ Получаем текущий баланс конкретного юзера """
    model = Balance

    def get_queryset(self):
        """ Фильтруем запрос """
        return Balance.objects.filter(Q(user_id=self.kwargs.get('pk'), lesson__is_active=True) | Q(user_id=self.kwargs.get('pk'), lesson=None))


class BalanceAllUserListView(ListView):
    """ Получаем полный баланс конкретного юзера """
    model = Balance

    def get_queryset(self):
        """ Фильтруем запрос """
        return Balance.objects.filter(user_id=self.kwargs.get('pk'))


class BalanceUpdateView(UpdateView):
    """ Контроллер обновления баланса """
    model = Balance
    form_class = BalanceUpdateForm
    success_url = reverse_lazy('balance:balance_list')


class BalanceDeleteView(DeleteView):
    """ Контроллер удаления внесения денег """
    model = Balance
    success_url = reverse_lazy('balance:balance_list')
