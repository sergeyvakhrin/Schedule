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


class BalanceUpdateView(UpdateView):
    """ Контроллер обновления баланса """
    model = Balance
    form_class = BalanceUpdateForm
    success_url = reverse_lazy('balance:balance_list')

    # def form_valid(self, form):
    #     """ Отслеживаем изменение платежа и меняем сумму в User """
    #     user = form.cleaned_data['user']
    #     old_amount = form.initial['amount']
    #     new_amount = form.cleaned_data['amount']
    #     correct_sum = old_amount - new_amount
    #     user.cash_balance -= correct_sum
    #     user.save()
    #     return super().form_valid(form)


class BalanceDeleteView(DeleteView):
    """ Контроллер удаления внесения денег """
    model = Balance
    success_url = reverse_lazy('balance:balance_list')

    # def form_valid(self, form):
    #     """ Отслеживаем удаление платежа и меняем сумму в User """
    #     user = self.object.user
    #     del_amount = self.object.amount
    #     user.cash_balance -= del_amount
    #     user.save()
    #     return super().form_valid(form)
