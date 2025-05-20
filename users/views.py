import secrets
import smtplib
import os

from django.contrib.auth import logout
from django.contrib.auth.hashers import make_password
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import CreateView, UpdateView, ListView, DetailView, DeleteView

from balance.models import Balance
from balance.services import get_balance
from config.settings import MEDIA_ROOT
from mailing.models import StaffPerson
from users.forms import UserProfileForm, UserRegisterForm, UserCreateForm, UserManagerForm, MyAuthenticationForm
from users.models import User, CHOICES_USER, resize_and_pad_image
from users.services import create_users
from users.tasks import send_mail_registerview, send_mail_recovery_password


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
        token = secrets.token_hex(16)
        user.token = token
        user.email = user.email.lower()
        # user.status = CHOICES_USER.get('student')
        user.status = 'student'

        user.avatar = resize_and_pad_image(user.avatar, target_size=(1024, 768))

        user.save()

        create_users(user)

        host = self.request.get_host()  # TODO: включить на рабочем сервере
        # host = 'localhost.parlamentsv.netcraze.link'
        send_mail_registerview.delay(token, user.email, host)

        return super().form_valid(form)


class UserCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """ Контроллер создания пользователя вручную. """
    model = User
    form_class = UserCreateForm
    permission_required = 'users.add_user'
    template_name = 'users/register.html'

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(UserCreateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        user = form.save()
        token = secrets.token_hex(16)
        user.token = token
        user.email = user.email.lower()
        user.avatar = resize_and_pad_image(user.avatar, target_size=(1024, 768))
        user.save()

        create_users(user)

        host = self.request.get_host()  # TODO: включить на рабочем сервере
        # host = 'localhost.parlamentsv.netcraze.link'
        send_mail_registerview.delay(token, user.email, host)

        return super().form_valid(form)


    def get_success_url(self):
        """ Выбираем урл в зависимости от создаваемого объекта """
        obj = self.object
        if obj.status == 'staff' or obj.status == 'moderator' or obj.status == 'director':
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

        try:
            server_response = send_mail_recovery_password.delay(token, email)
        except:
            print('recovery_password', 'False')

        if not user_recovery_password.is_active:
            user_recovery_password.is_active = True
            user_recovery_password.save()
            return redirect(reverse('users:login'))
    return render(request, 'users/recovery_password_form.html')


class ProfileView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    permission_required = 'users.change_user'
    success_url = reverse_lazy('mailing:home')

    # TODO: Реализовать логику отображения полей верификации почты, телефона и телеграм и саму верификацию

    def form_valid(self, form):
        """ Фото по умолчанию """
        path_avatar = self.object.avatar
        try:
            file_path = os.path.join(MEDIA_ROOT, path_avatar)
        except:
            self.object.avatar = ''

        obj = form.save()
        if obj.avatar == '':
            obj.avatar = 'pic.jpg'
        else:
            obj.avatar = resize_and_pad_image(obj.avatar, target_size=(1024, 768))
        obj.save()
        return super().form_valid(form)

    def get_object(self, queryset=None):
        """ Обновляет баланс при входе в профиль """
        auth_user = self.request.user
        get_balance(auth_user)
        return self.request.user

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(ProfileView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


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

    def get_form_kwargs(self):
        """ Передаем авторизированного пользователя в forms """
        kwargs = super(UserUpdateView, self).get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        """ Сжатие фото """
        path_avatar = self.object.avatar
        try:
            file_path = os.path.join(MEDIA_ROOT, path_avatar)
        except:
            self.object.avatar = ''

        obj = form.save()
        image = obj.avatar
        if image == '':
            obj.avatar = 'pic.jpg'
        else:
            obj.avatar = resize_and_pad_image(image, target_size=(1024, 768))
        obj.save()

        return super().form_valid(form)


class UserDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = User
    permission_required = 'users.delete_user'
    success_url = reverse_lazy('mailing:home')

    def form_valid(self, form):
        """ Запрещаем удаление пользователей с движением денег """
        success_url = self.get_success_url()
        balance_user = Balance.objects.filter(user=self.object)

        if balance_user:
            self.object.is_active = False
            self.object.save()
            if self.object.status != 'student':
                self.object.user_staff.is_active = False
                self.object.user_staff.save()
            else:
                self.object.student.is_active = False
                self.object.student.save()
            return HttpResponse(f'Нельзя удалять пользователя по которому было движение денег!!! Пользователь {self.object} переведен в ранг не активных.')
        self.object.delete()
        return HttpResponseRedirect(success_url)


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


