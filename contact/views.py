from django.contrib.auth.models import Group
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, UpdateView, CreateView

from balance.models import ConfigSchool
from contact.forms import ContactCreateForm
from contact.models import Contact


class ContactListView(ListView):
    """  """
    model = Contact

    def get_queryset(self):
        """ Добавляем реквизиты в контакты """
        group_dir = Group.objects.get(name='director')
        perms_dir = group_dir.permissions.all()
        print(perms_dir)


        contact = Contact.objects.all()
        configschool = ConfigSchool.objects.all().first()
        if contact.count() <= 0 and configschool:
            contact = Contact.objects.create(text=f'{configschool.name}\n{configschool.inn}\n{configschool.ogrn}\n{configschool.rs}\n{configschool.bik}\n{configschool.bank}\n{configschool.ks}\n{configschool.address}\n{configschool.okved}\n{configschool.description}\n')
            return Contact.objects.all()
        if len(contact.first().text) == 0 and configschool:
            contact = contact.first()
            contact.text = f'{configschool.name}\n{configschool.inn}\n{configschool.ogrn}\n{configschool.rs}\n{configschool.bik}\n{configschool.bank}\n{configschool.ks}\n{configschool.address}\n{configschool.okved}\n{configschool.description}\n'
            contact.save()
            return Contact.objects.all()
        return contact


class ContactCreateView(CreateView):
    """  """
    model = Contact
    form_class = ContactCreateForm
    permission_required = 'contact.add_contact'
    success_url = reverse_lazy('contact:contact_list')


class ContactUpdateView(UpdateView):
    """  """
    model = Contact
    form_class = ContactCreateForm
    permission_required = 'contact.change_contact'
    success_url = reverse_lazy('contact:contact_list')
