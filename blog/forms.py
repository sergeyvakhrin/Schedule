from django.forms import ModelForm

from blog.models import Blog
from mailing.forms import StyleMixin


class BlogForm(StyleMixin, ModelForm):
    """ Форма для изменения данных блога. """

    class Meta:
        model = Blog
        fields = ("title", "post", "image", 'is_published')
