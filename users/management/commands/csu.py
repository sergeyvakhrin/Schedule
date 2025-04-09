from django.contrib.auth.models import Group
from django.core.management import BaseCommand

from balance.models import ConfigSchool
from users.models import User


class Command(BaseCommand):

    def handle(self, *args, **options):

        group = Group.objects.filter(name='admin').exists()
        if not group:
            group_admin = Group.objects.create(name='admin')

            admin_user = User.objects.filter(is_superuser=True).exists()
            if not admin_user:
                user = User.objects.create(
                    email='admin@sky.pro',
                    first_name='Admin',
                    last_name='SkyPro',
                    is_staff=True,
                    is_superuser=True,
                    status="admin",
                )

                user.set_password('1234')
                user.save()

                if group_admin:
                    user.groups.add(group_admin)

        group = Group.objects.filter(name='director').exists()
        if not group:
            Group.objects.create(name='director')

        group = Group.objects.filter(name='moderators').exists()
        if not group:
            Group.objects.create(name='moderators')

        group = Group.objects.filter(name='staff').exists()
        if not group:
            Group.objects.create(name='staff')

        group = Group.objects.filter(name='students').exists()
        if not group:
            Group.objects.create(name='students')

        config = ConfigSchool.objects.all()
        if config is None:
            ConfigSchool.objects.create(name="Школа Вокала Тольятти")
