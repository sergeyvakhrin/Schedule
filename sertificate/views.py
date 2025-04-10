from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView

from sertificate.forms import SertificateForm, SertificateGenerationForm
from sertificate.models import Sertificate
from sertificate.services import generation_sertificate


class SertificateListView(ListView):
    """ Контроллер вывода всех сертификатов """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'


class SertificateCreateView(CreateView):
    """ Контроллер генерации сертификатов """
    model = Sertificate
    form_class = SertificateForm
    permission_required = 'sertificate.add_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')


class SertificateGenerationCreateView(CreateView):
    """ Контроллер автоматической генерации сертификатов """
    model = Sertificate
    form_class = SertificateGenerationForm
    permission_required = 'sertificate.add_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')

    def form_valid(self, form):
        """ Создаем 10шт сертификатов """
        obj = form.save()
        generation_sertificate(obj)

        return super().form_valid(form)


class SertificateDetailView(DetailView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.view_sertificate'


class SertificateUpdateView(UpdateView):
    """  """
    model = Sertificate
    form_class = SertificateForm
    permission_required = 'sertificate.change_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')


class SertificateDeleteView(DeleteView):
    """  """
    model = Sertificate
    permission_required = 'sertificate.delete_sertificate'
    success_url = reverse_lazy('sertificate:sertificate_list')
