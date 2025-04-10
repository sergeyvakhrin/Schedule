from django.urls import path

from sertificate.apps import SertificateConfig
from sertificate.views import SertificateListView, SertificateCreateView, SertificateDetailView, SertificateUpdateView, \
    SertificateDeleteView, SertificateGenerationCreateView, SertificateActiveListView, SertificatePresentationListView

app_name = SertificateConfig.name

urlpatterns = [
    path('list/', SertificateListView.as_view(), name='sertificate_list'),
    path('list/active/', SertificateActiveListView.as_view(), name='sertificate_is_active_list'),
    path('list/presentation/', SertificatePresentationListView.as_view(), name='sertificate_presentation_list'),
    path('create/', SertificateCreateView.as_view(), name='sertificate_create'),
    path('generation/', SertificateGenerationCreateView.as_view(), name='generation_sertificate_create'),
    path('detail/<int:pk>/', SertificateDetailView.as_view(), name='sertificate_detail'),
    path('update/<int:pk>/', SertificateUpdateView.as_view(), name='sertificate_update'),
    path('delete/<int:pk>/', SertificateDeleteView.as_view(), name='sertificate_delete'),
]
