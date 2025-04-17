from django.urls import path

from contact.apps import ContactConfig
from contact.views import ContactListView, ContactUpdateView, ContactCreateView

app_name = ContactConfig.name

urlpatterns = [
    path('', ContactListView.as_view(), name='contact_list'),
    path('create/', ContactCreateView.as_view(), name='contact_create'),
    path('update/<int:pk>', ContactUpdateView.as_view(), name='contact_update'),

]