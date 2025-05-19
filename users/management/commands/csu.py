from django.contrib.auth.models import Group, Permission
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
                    status="director",
                )

                user.set_password('1234')
                user.save()

                if group_admin:
                    user.groups.add(group_admin)

        group = Group.objects.filter(name='director').exists()
        if not group:
            Group.objects.create(name='director')
            # id_perms_user = auth_user.groups.all().first().permissions.all().values_list('id', flat=True)
            id_perms_group = [58, 59, 60, 61, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 95, 96, 97, 98, 106, 107, 108, 109, 50, 51, 52, 53, 21, 22, 23, 24, 25, 26, 27, 28, 54, 55, 56, 57, 29, 33, 30, 31, 32, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 99, 103, 104, 105, 100, 101, 102, 90, 94, 91, 92, 93]
            perms_obj = Permission.objects.filter(pk__in=id_perms_group)
            group_use = Group.objects.get(name='director')
            group_use.permissions.set(perms_obj)
            group_use.save()

        group = Group.objects.filter(name='moderators').exists()
        if not group:
            Group.objects.create(name='moderators')
            id_perms_group = [58, 59, 61, 66, 67, 69, 70, 71, 73, 74, 75, 77, 78, 79, 81, 95, 96, 97, 98, 106, 107, 109, 50, 51, 53, 21, 22, 23, 24, 25, 26, 28, 54, 55, 57, 29, 30, 31, 32, 38, 39, 41, 42, 43, 45, 46, 47, 49, 99, 103, 105, 100, 101, 102, 90, 91, 93]
            perms_obj = Permission.objects.filter(pk__in=id_perms_group)
            group_use = Group.objects.get(name='moderators')
            group_use.permissions.set(perms_obj)
            group_use.save()

        group = Group.objects.filter(name='staff').exists()
        if not group:
            Group.objects.create(name='staff')
            id_perms_group = [98, 109, 53, 21, 22, 24, 28, 57, 29, 30, 32, 41, 45, 49, 102, 91, 93]
            perms_obj = Permission.objects.filter(pk__in=id_perms_group)
            group_use = Group.objects.get(name='staff')
            group_use.permissions.set(perms_obj)
            group_use.save()

        group = Group.objects.filter(name='students').exists()
        if not group:
            Group.objects.create(name='students')
            id_perms_group = [81, 98, 109, 53, 24, 28, 57, 32, 38, 45, 49, 102, 91, 93]
            perms_obj = Permission.objects.filter(pk__in=id_perms_group)
            group_use = Group.objects.get(name='students')
            group_use.permissions.set(perms_obj)
            group_use.save()



        config = ConfigSchool.objects.all()
        if config is None:
            ConfigSchool.objects.create(name="Школа Вокала Тольятти")
