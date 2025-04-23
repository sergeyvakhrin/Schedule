from django.urls import path

from sertificate.apps import SertificateConfig
from sertificate.views import SertificateListView, SertificateCreateView, SertificateDetailView, SertificateUpdateView, \
    SertificateDeleteView, SertificateGenerationCreateView, SertificateActiveListView, SertificatePresentationListView, \
    SertificateUserActiveListView, SertificateUserPresentationListView, SertificateFreeListView, SubscriptionListView, \
    SubscriptionIsActiveListView, SubscriptionNotActiveListView, SubscriptionUpdateView, SubscriptionCreateView, \
    SubscriptionDeleteView

app_name = SertificateConfig.name

urlpatterns = [
    path('list/', SertificateListView.as_view(), name='sertificate_list'),
    path('list/active/', SertificateActiveListView.as_view(), name='sertificate_is_active_list'),
    path('list/presentation/', SertificatePresentationListView.as_view(), name='sertificate_presentation_list'),
    path('list/user/active/', SertificateUserActiveListView.as_view(), name='sertificate_user_is_active_list'),
    path('list/user/presentation/', SertificateUserPresentationListView.as_view(), name='sertificate_user_presentation_list'),
    path('list/user/free/', SertificateFreeListView.as_view(), name='sertificate_free_list'),

    path('create/', SertificateCreateView.as_view(), name='sertificate_create'),
    path('generation/', SertificateGenerationCreateView.as_view(), name='generation_sertificate_create'),
    path('detail/<int:pk>/', SertificateDetailView.as_view(), name='sertificate_detail'),
    path('update/<int:pk>/', SertificateUpdateView.as_view(), name='sertificate_update'),
    path('delete/<int:pk>/', SertificateDeleteView.as_view(), name='sertificate_delete'),

    path('subscription/list/', SubscriptionListView.as_view(), name='subscription_list'),
    path('subscription/list/is_active/', SubscriptionIsActiveListView.as_view(), name='subscription_list_is_active'),
    path('subscription/list/not_active/', SubscriptionNotActiveListView.as_view(), name='subscription_list_not_active'),
    path('subscription/update/<int:pk>/', SubscriptionUpdateView.as_view(), name='subscription_update'),
    path('subscription/create/', SubscriptionCreateView.as_view(), name='subscription_create'),
    path('subscription/delete/<int:pk>/', SubscriptionDeleteView.as_view(), name='subscription_delete'),
]
