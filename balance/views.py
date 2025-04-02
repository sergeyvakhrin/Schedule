from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView

from balance.forms import BalanceCreateForm, BalanceUpdateForm


# class BalanceCreateView(CreateView):          # TODO: Все это переделать. Будет работать иначе. Одна таблица + и -
#     """ Контроллер создания прихода денег """
#     model = Payment
#     form_class = BalanceCreateForm
#     success_url = reverse_lazy('mailing:home')
#
#     def form_valid(self, form):
#         """ Получает user и прибавляет к user.cash_balance введенную сумму """
#         user = form.cleaned_data['user']
#         amount = form.cleaned_data['amount']
#         user.cash_balance += amount
#         user.save()
#         return super().form_valid(form)
#
#
# class BalanceListView(ListView):
#     """ Контроллер вывода списка всех внесений денег """
#     model = Payment
#
#
# class BalanceUpdateView(UpdateView):
#     """ Контроллер обновления баланса """
#     model = Payment
#     form_class = BalanceUpdateForm
#     success_url = reverse_lazy('balance:balance_list')
#
#     def form_valid(self, form):
#         """ Отслеживаем изменение платежа и меняем сумму в User """
#         user = form.cleaned_data['user']
#         old_amount = form.initial['amount']
#         new_amount = form.cleaned_data['amount']
#         correct_sum = old_amount - new_amount
#         user.cash_balance -= correct_sum
#         user.save()
#         return super().form_valid(form)
#
#
# class BalanceDeleteView(DeleteView):
#     """ Контроллер удаления внесения денег """
#     model = Payment
#     success_url = reverse_lazy('balance:balance_list')
#
#     def form_valid(self, form):
#         """ Отслеживаем удаление платежа и меняем сумму в User """
#         user = self.object.user
#         del_amount = self.object.amount
#         user.cash_balance -= del_amount
#         user.save()
#         return super().form_valid(form)
