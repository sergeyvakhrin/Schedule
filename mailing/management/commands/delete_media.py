# Просто используйте эту программу для удаления ваших неиспользуемых медиафайлов.
#
# Эта команда удаляет все медиафайлы из каталога MEDIA_ROOT, на которые больше не ссылаются никакие модели из установленных приложений.

import os
from django.core.management.base import BaseCommand

from django.conf import settings
class Command(BaseCommand):

    def handle(self, *args, **options):
        physical_files = set()
        db_files = set()

        media_root = getattr(settings, 'MEDIA_ROOT', None)
        if media_root is not None:
            for relative_root, dirs, files in os.walk(media_root):
                for file_ in files:
                    relative_file = os.path.join(os.path.relpath(relative_root, media_root), file_)
                    physical_files.add(relative_file)

         deletables = physical_files - db_files
         if deletables:
            for file_ in deletables:
                os.remove(os.path.join(media_root, file_))
