from django.urls import path
from django.views.decorators.cache import cache_page

from mailing.apps import MailingConfig
from mailing.views import home, LessonListView, StaffPersonListView, DisciplinesListView, AudienceListView, \
    StudentListView, GroupStudentsListView, DateScheduleListView, LessonCreateView, LessonDetailView, LessonUpdateView, \
    LessonDeleteView, StaffListView, StaffDetailView, StaffUpdateView, StudListView, StudDetailView, StudUpdateView, \
    GroupListView, GroupDetailView, GroupUpdateView, DiscipListView, DiscipDetailView, DiscipUpdateView, AudienListView, \
    AudienDetailView, AudienUpdateView, DiscipCreateView, AudienCreateView, GroupCreateView, \
    ReportLessonListView, ReportLessonDeleteListView, ReportLessonDetailView, ReportLessonUpdateView, \
    ReportLessonDeleteView, LessonReportCreateView

app_name = MailingConfig.name

urlpatterns = [
    # path('mailing/', MailingListView.as_view(), name='mailing_list'),
    # path('mailing/<int:pk>/view/', MailingDetailView.as_view(), name='mailing_detail'),
    # path('mailing/create/', MailingCreateView.as_view(), name="mailing_create"),
    # path('mailing/<int:pk>/update/', MailingUpdateView.as_view(), name="mailing_update"),
    # path('mailing<int:pk>/delete/', MailingDeleteView.as_view(), name="mailing_delete"),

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

    path('group/', GroupListView.as_view(), name='group_list'),
    path('group/detail/<int:pk>/', GroupDetailView.as_view(), name='group_detail'),
    path('group/update/<int:pk>/', GroupUpdateView.as_view(), name='group_update'),
    path('group/create/', GroupCreateView.as_view(), name='group_create'),
    path('groupstudent/<int:pk>/', GroupStudentsListView.as_view(), name='groupstudents_schedule'),


    path('dateschedule/', DateScheduleListView.as_view(), name='date_schedule'),



    # path('message/', MessageListView.as_view(), name='message_list'),
    # path('message/<int:pk>/view/', MessageDetailView.as_view(), name='message_detail'),
    # path('message/create/', MessageCreateView.as_view(), name="message_create"),
    # path('message/<int:pk>/update/', MessageUpdateView.as_view(), name="message_update"),
    # path('message<int:pk>/delete/', MessageDeleteView.as_view(), name="message_delete"),

    # path('client/', ClientListView.as_view(), name='client_list'),
    # path('client/<int:pk>/view/', ClientDetailView.as_view(), name='client_detail'),
    # path('client/create/', ClientCreateView.as_view(), name="client_create"),
    # path('client/<int:pk>/update/', ClientUpdateView.as_view(), name="client_update"),
    # path('client<int:pk>/delete/', ClientDeleteView.as_view(), name="client_delete"),

    # path('attempt/', AttemptListView.as_view(), name='attempt_list'),
    # path('attempt/<int:pk>/view/', AttemptDetailView.as_view(), name='attempt_detail'),
]