from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from blog.forms import BlogForm
from blog.models import Blog
from config.settings import MEDIA_ROOT
import os


class BlogListView(ListView):
    model = Blog

    def get_queryset(self, *args, **kwargs):
        queryset = super().get_queryset(*args, **kwargs)
        # Исключаем is_published=False
        queryset = queryset.filter(is_published=True)
        return queryset


class BlogCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Blog
    permission_required = 'blog.add_blog'
    form_class = BlogForm
    # fields = ("title", "post", "image",)
    success_url = reverse_lazy('blog:blog_list', )

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class BlogUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Blog
    permission_required = 'blog.change_blog'
    form_class = BlogForm
    # fields = ("title", "post", "image")
    success_url = reverse_lazy('blog:blog_list')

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
            obj.save()
        return super().form_valid(form)


class BlogDetailView(DetailView):
    model = Blog

    def get_object(self, queryset=None):
        self.object = super().get_object(queryset)
        self.object.views_count += 1
        self.object.save()
        return self.object


class BlogDeleteView(DeleteView):
    """ Контроллер удаления статьи """
    model = Blog
    permission_required = 'blog.delete_blog'
    success_url = reverse_lazy('blog:blog_list')

