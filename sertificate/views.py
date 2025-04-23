from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView

from config.settings import TOKEN_SERTIFICATE_SIZE
from sertificate.forms import SertificateForm, SertificateGenerationForm, SertificateCreateForm, SubscriptionCreateForm, SubscriptionUpdateForm
from sertificate.models import Sertificate, Subscription
from sertificate.services import generation_sertificate

import secrets


class SertificateListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех сертификатов """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        return Sertificate.objects.all().order_by('is_active', '-created_at', 'user')


class SertificateActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех is_active=True сертификатов """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        return Sertificate.objects.filter(is_active=True, presentation=False).order_by('user')


class SertificatePresentationListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех presentation=True сертификатов """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        return Sertificate.objects.filter(presentation=True).order_by('user')


class SertificateUserActiveListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        user = self.request.user
        return Sertificate.objects.filter(user=user, is_active=True, presentation=False)


class SertificateUserPresentationListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        user = self.request.user
        return Sertificate.objects.filter(user=user, presentation=True)


class SertificateFreeListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'

    def get_queryset(self):
        """  """
        user = self.request.user
        return Sertificate.objects.filter(is_active=False, presentation=False)



class SertificateCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер генерации сертификатов """
    model = Sertificate
    form_class = SertificateCreateForm
    permission_required = 'sertificate.add_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')


class SertificateGenerationCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер автоматической генерации сертификатов """
    model = Sertificate
    form_class = SertificateGenerationForm
    permission_required = 'sertificate.add_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')

    def form_valid(self, form):
        """ Создаем 10шт сертификатов """
        obj = form.save()
        sertificates = Sertificate.objects.all().values_list('token', flat=True)
        while True:
            token = secrets.token_hex(TOKEN_SERTIFICATE_SIZE)
            if not token in sertificates:
                break
        obj.token = token
        obj.save()

        generation_sertificate(obj)

        return super().form_valid(form)


class SertificateDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'


class SertificateUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """  """
    model = Sertificate
    form_class = SertificateForm
    permission_required = 'sertificate.change_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SertificateUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        """ Если сертификат вручили, ставим is_active=False """
        obj = form.save()
        if obj.user:
            obj.is_active = True
            obj.save()

        return super().form_valid(form)


class SertificateDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.delete_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')


#############################################################################


class SubscriptionListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """ Контроллер вывода всех абонементов """
    model = Subscription
    permission_required = 'sertificate.view_subscription'
    template_name = 'sertificate/subscription_list.html'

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
    permission_required = 'sertificate.view_subscription'
    template_name = 'sertificate/subscription_list.html'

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
    permission_required = 'sertificate.view_subscription'
    template_name = 'sertificate/subscription_list.html'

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
    permission_required = 'sertificate.change_subscription'
    template_name = 'sertificate/subscription_form.html'
    success_url = reverse_lazy('sertificate:subscription_list_is_active', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SubscriptionUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class SubscriptionCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания абонементов """
    model = Subscription
    form_class = SubscriptionCreateForm
    permission_required = 'sertificate.add_subscription'
    template_name = 'sertificate/subscription_form.html'
    success_url = reverse_lazy('sertificate:subscription_list_is_active', )

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(SubscriptionCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class SubscriptionDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """ Контроллер удаления абонементов """
    model = Subscription
    permission_required = 'sertificate.delete_subscription'
    success_url = reverse_lazy('sertificate:subscription_list_is_active', )


















