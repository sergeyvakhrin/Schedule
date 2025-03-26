import secrets
import smtplib

from django.contrib.auth import logout
from django.contrib.auth.hashers import make_password
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import CreateView, UpdateView, ListView, DetailView, DeleteView

from blog.models import Blog
from config.settings import EMAIL_HOST_USER
from users.forms import UserProfileForm, UserRegisterForm, UserCreateForm, UserManagerForm, MyAuthenticationForm
from users.models import User, CHOICES_USER
from users.services import create_users


class UserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = User
    permission_required = 'users.view_user'


class UserDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = User
    permission_required = 'users.view_user'

    # TODO: Реализовать логику отображения полей верификации почты, телефона и телеграм и саму верификацию


class RegisterView(CreateView):
    model = User
    form_class = UserRegisterForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        user = form.save()
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        user.email_confirm = False
        user.phone_confirm = False
        user.tg_confirm = False
        token = secrets.token_hex(16)
        user.token = token
        # Присваиваем пользователю группу Пользователи
        # user.groups.add(Group.objects.get(name='usersmailing'))
        user.email = user.email.lower()
        user.status = CHOICES_USER.get('student')
        user.save()
        create_users(user)
        # host = self.request.get_host() # TODO: включить на рабочем сервере
        host = 'localhost.parlamentsv.netcraze.link'
        url = f'http://{host}/users/email-confirm/{token}/'
        try:
            server_response = send_mail(
                subject="Подтверждение почты",
                message=f"Перейти по ссылке для подтвеждения почты: {url}",
                from_email=EMAIL_HOST_USER,
                recipient_list=[user.email]
            )
            return super().form_valid(form)
        except smtplib.SMTPException as server_response:
            return HttpResponse(f"Такая почта не существует!\n{server_response}")


class UserCreateView(CreateView):
    """ Контроллер создания пользователя вручную. """
    model = User
    form_class = UserCreateForm
    template_name = 'users/register.html'
    # success_url = reverse_lazy('mailing:stud_list')

    def form_valid(self, form):
        user = form.save()
        token = secrets.token_hex(16)
        user.token = token
        # Присваиваем пользователю группу Пользователи
        # user.groups.add(Group.objects.get(name='usersmailing'))
        user.email = user.email.lower()
        user.save() # TODO: ПЕРЕНЕСТИ в TRY
        create_users(user) # TODO: ПЕРЕНЕСТИ в TRY
        # host = self.request.get_host() # TODO: включить на рабочем сервере
        host = 'localhost.parlamentsv.netcraze.link'
        url = f'http://{host}/users/email-confirm/{token}/'
        # try:                                          # TODO: включить на рабочем сервере
        #     server_response = send_mail(
        #         subject="Подтверждение почты",
        #         message=f"Перейти по ссылке для подтвеждения почты: {url}",
        #         from_email=EMAIL_HOST_USER,
        #         recipient_list=[user.email]
        #     )
        #     return super().form_valid(form)
        # except smtplib.SMTPException as server_response:
        #     return HttpResponse(f"Такая почта не существует!\n{server_response}")
        return super().form_valid(form)

    def get_success_url(self):
        """ Выбираем урл в зависимости от создаваемого объекта """
        obj = self.object
        if obj.status == 'staff':
            return reverse_lazy('mailing:staff_list')
        if obj.status == 'student':
            return reverse_lazy('mailing:stud_list')


def recovery_password(request):
    if request.method == "POST":
        email = request.POST.get('email').lower()
        token = secrets.token_hex(8)
        try:
            user_recovery_password = get_object_or_404(User, email=email)
            user_recovery_password.is_active = False
        except:
            context = {'user_email_not_exists': f'Пользователь с почтой {email} не зарегистрирован!'}
            return render(request, 'users/login.html', context=context)
        user_recovery_password.password = make_password(token)
        user_recovery_password.save()
        send_mail(
                  subject="Смена пароля",
                  message=f"Автоматически сформированный пароль: {token}",
                  from_email=EMAIL_HOST_USER,
                  recipient_list=[email]
                )
        if not user_recovery_password.is_active:
            user_recovery_password.is_active = True
            user_recovery_password.save()
            return redirect(reverse('users:login'))
    return render(request, 'users/recovery_password_form.html')


class ProfileView(LoginRequiredMixin,UpdateView):
    model = User
    form_class = UserProfileForm
    # permission_required = 'users.change_profile'
    success_url = reverse_lazy('users:profile')

    # TODO: Реализовать логику отображения полей верификации почты, телефона и телеграм и саму верификацию

    def get_object(self, queryset=None):
        return self.request.user


class MyLoginView(LoginView):
    model = User
    form_class = MyAuthenticationForm


def logout_view(request):
    logout(request)
    return redirect('/')


class UserUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = User
    form_class = UserManagerForm
    permission_required = 'users.change_user'
    success_url = reverse_lazy('users:user_list', )

    # TODO: Реализовать логику отображения полей верификации почты, телефона и телеграм и саму верификацию


class UserDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = User
    permission_required = 'users:delete_user'
    success_url = reverse_lazy('users:user_list')



def email_verification(request, token): # TODO: добавить в личном кабинете ручную верификацию почты
    user = get_object_or_404(User, token=token)
    user.email_confirm = True
    user.save()
    return redirect(reverse('users:login'))


def phone_verification(request, token): # TODO: добавить в личном кабинете ручную верификацию телефона по смс
    user = get_object_or_404(User, token=token)
    user.phone_confirm = True
    user.save()
    return redirect(reverse('users:login'))


def tg_verification(request, token):  # TODO: добавить в личном кабинете ручную верификацию телеграм по сообщению
    user = get_object_or_404(User, token=token)
    user.tg_confirm = True
    user.save()
    return redirect(reverse('users:login'))
