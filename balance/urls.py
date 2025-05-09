from django.urls import path

from balance.apps import BalanceConfig
from balance.services import save_xls
from balance.views import BalanceStudentCreateView, BalanceStaffCreateView, BalanceListView, BalanceUpdateView, \
    BalanceDeleteView, BalanceUserListView, BalanceAllUserListView, ConfigSchoolListView, ConfigSchoolUpdateView, \
    ConfigSchoolCreateView, ConfigSchoolDeleteView, SubscriptionListView, SubscriptionIsActiveListView, \
    SubscriptionNotActiveListView, SubscriptionUpdateView, SubscriptionCreateView, SubscriptionDetailView, \
    SubscriptionDeleteView, OpenShiftListView, OpenShiftOpenCreateView, OpenShiftCloseCreateView, OpenShiftUpdateView, \
    BalanceMonthListView, BalanceCashRegisterListView

app_name = BalanceConfig.name

urlpatterns = [
    path('create/student/', BalanceStudentCreateView.as_view(), name='balance_create_student'),
    path('create/staff/', BalanceStaffCreateView.as_view(), name='balance_create_staff'),
    path('list/', BalanceListView.as_view(), name='balance_list'),
    path('list/month/', BalanceMonthListView.as_view(), name='balance_month_list'),
    path('list/cashregister/', BalanceCashRegisterListView.as_view(), name='balance_cash_register_list'),
    path('list/user/<int:pk>/', BalanceUserListView.as_view(), name='user_balance_list'),
    path('list/user/all/<int:pk>/', BalanceAllUserListView.as_view(), name='user_balance_all_list'),
    path('update/<int:pk>/', BalanceUpdateView.as_view(), name='balance_update'),
    path('delete/<int:pk>/', BalanceDeleteView.as_view(), name='balance_delete'),

    path('save/', save_xls, name='save_xls'),

    path('config/', ConfigSchoolListView.as_view(), name='configschool_list'),
    path('config/create/', ConfigSchoolCreateView.as_view(), name='configschool_create'),
    path('config/update/<int:pk>/', ConfigSchoolUpdateView.as_view(), name='configschool_update'),
    path('config/delete/<int:pk>/', ConfigSchoolDeleteView.as_view(), name='configschool_delete'),

    path('subscription/list/', SubscriptionListView.as_view(), name='subscription_list'),
    path('subscription/list/is_active/', SubscriptionIsActiveListView.as_view(), name='subscription_list_is_active'),
    path('subscription/list/not_active/', SubscriptionNotActiveListView.as_view(), name='subscription_list_not_active'),
    path('subscription/update/<int:pk>/', SubscriptionUpdateView.as_view(), name='subscription_update'),
    path('subscription/create/', SubscriptionCreateView.as_view(), name='subscription_create'),
    path('subscription/detail/<int:pk>/', SubscriptionDetailView.as_view(), name='subscription_detail'),
    path('subscription/delete/<int:pk>/', SubscriptionDeleteView.as_view(), name='subscription_delete'),

    path('openshift/', OpenShiftListView.as_view(), name='openshift_list'),
    path('openshift/create/open/', OpenShiftOpenCreateView.as_view(), name='openshiftopen_create'),
    path('openshift/create/close/', OpenShiftCloseCreateView.as_view(), name='openshiftclose_create'),
    path('openshift/update/<int:pk>/', OpenShiftUpdateView.as_view(), name='openshift_update'),
]