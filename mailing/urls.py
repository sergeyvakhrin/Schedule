from django.urls import path
from django.views.decorators.cache import cache_page

from mailing.apps import MailingConfig
from mailing.views import home, LessonListView, StaffPersonListView, DisciplinesListView, AudienceListView, \
    StudentListView, GroupStudentsListView, DateScheduleListView, LessonCreateView, LessonDetailView, LessonUpdateView, \
    LessonDeleteView, StaffListView, StaffDetailView, StaffUpdateView, StudListView, StudDetailView, StudUpdateView, \
    GroupListView, GroupDetailView, GroupUpdateView, DiscipListView, DiscipDetailView, DiscipUpdateView, AudienListView, \
    AudienDetailView, AudienUpdateView, DiscipCreateView, AudienCreateView, GroupCreateView, \
    ReportLessonListView, ReportLessonDeleteListView, ReportLessonDetailView, ReportLessonUpdateView, \
    ReportLessonDeleteView, LessonReportCreateView, StaffDeleteView, StudDeleteView, SingUpLessonUserCreateView, \
    SingUpLessonGuestCreateView, SingUpLessonListView, SingUpLessonUpdateView, SingUpLessonIsActiveListView, \
    SingUpLessonNotActiveListView, GroupDeleteView

app_name = MailingConfig.name

urlpatterns = [
    path('', home, name='home'),

    path('lesson/', LessonListView.as_view(), name='lesson_schedule'),
    path('lesson/create/', LessonCreateView.as_view(), name='lesson_create'),
    path('lesson/<int:pk>/', LessonDetailView.as_view(), name='lesson_detail'),
    path('lesson/<int:pk>/update/', LessonUpdateView.as_view(), name="lesson_update"),
    path('lesson<int:pk>/delete/', LessonDeleteView.as_view(), name="lesson_delete"),

    path('lesson/report/', ReportLessonListView.as_view(), name='creation_report'),
    # TODO: Добавить возможность проваливаться в детали созданных или не созданных уроков для изменения, когда переделаю работы ReportLesson через ID, а пока это не возможно
    path('lesson/report/delete/', ReportLessonDeleteListView.as_view(), name='creation_delete'),
    path('lesson/report/detail/<int:pk>/', ReportLessonDetailView.as_view(), name='reportlesson_detail'),
    path('lesson/report/update/<int:pk>/', ReportLessonUpdateView.as_view(), name='reportlesson_update'),
    path('lesson/report/delete/<int:pk>/', ReportLessonDeleteView.as_view(), name='reportlesson_delete'),
    path('lesson/create/report/', LessonReportCreateView.as_view(), name='lesson_create_report'),

    path('teacher/', StaffListView.as_view(), name='staff_list'),
    path('teacher/<int:pk>/', StaffPersonListView.as_view(), name='teacher_schedule'),
    path('teacher/detail/<int:pk>/', StaffDetailView.as_view(), name='staff_detail'),
    path('teacher/update/<int:pk>/', StaffUpdateView.as_view(), name='staff_update'),
    path('teacher/delete/<int:pk>/', StaffDeleteView.as_view(), name='staff_delete'),

    path('disciplines/<int:pk>/', DisciplinesListView.as_view(), name='disciplines_schedule'),
    path('discip/', DiscipListView.as_view(), name='discip_list'),
    path('discip/detail/<int:pk>/', DiscipDetailView.as_view(), name='discip_detail'),
    path('discip/update/<int:pk>/', DiscipUpdateView.as_view(), name='discip_update'),
    path('discip/create/', DiscipCreateView.as_view(), name='discip_create'),

    path('audience/<int:pk>/', AudienceListView.as_view(), name='audience_schedule'),
    path('audien/', AudienListView.as_view(), name='audien_list'),
    path('audien/detail/<int:pk>/', AudienDetailView.as_view(), name='audien_detail'),
    path('audien/update/<int:pk>/', AudienUpdateView.as_view(), name='audien_update'),
    path('audien/create/', AudienCreateView.as_view(), name='audien_create'),

    path('student/', StudListView.as_view(), name='stud_list'),
    path('student/<int:pk>/', StudentListView.as_view(), name='student_schedule'),
    path('student/detail/<int:pk>/', StudDetailView.as_view(), name='stud_detail'),
    path('student/update/<int:pk>/', StudUpdateView.as_view(), name='stud_update'),
    path('student/delete/<int:pk>/', StudDeleteView.as_view(), name='stud_delete'),

    path('group/', GroupListView.as_view(), name='group_list'),
    path('group/detail/<int:pk>/', GroupDetailView.as_view(), name='group_detail'),
    path('group/update/<int:pk>/', GroupUpdateView.as_view(), name='group_update'),
    path('group/create/', GroupCreateView.as_view(), name='group_create'),
    path('group/delete/<int:pk>/', GroupDeleteView.as_view(), name='group_delete'),
    path('groupstudent/<int:pk>/', GroupStudentsListView.as_view(), name='groupstudents_schedule'),

    path('dateschedule/', DateScheduleListView.as_view(), name='date_schedule'),

    path('singup/list/', SingUpLessonListView.as_view(), name='singup_list'),
    path('singup/list/is_active', SingUpLessonIsActiveListView.as_view(), name='singup_list_is_active'),
    path('singup/list/not_active', SingUpLessonNotActiveListView.as_view(), name='singup_list_not_active'),
    path('singup/update/<int:pk>', SingUpLessonUpdateView.as_view(), name='singup_update'),
    path('singup/create/user/', SingUpLessonUserCreateView.as_view(), name='singup_user_create'),
    path('singup/create/guest/', SingUpLessonGuestCreateView.as_view(), name='singup_guest_create'),


]