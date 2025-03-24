from mailing.models import StaffPerson, Audience, Student, GroupStudents, Discipline


def schedule_menu(request):
    """ Передаем в весь проект меню расписания (через settings.py TEMPLATES context_processors) """
    # staffpersons = StaffPerson.objects.filter(is_active=True).order_by() if StaffPerson.objects.filter(is_active=True).exists() else None
    # audiences = Audience.objects.filter(is_active=True) if Audience.objects.filter(is_active=True).exists() else None
    # students = Student.objects.filter(is_active=True).order_by() if Student.objects.filter(is_active=True).exists() else None
    # groupstudents = GroupStudents.objects.filter(is_active=True).order_by() if GroupStudents.objects.filter(is_active=True).exists() else None
    # disciplines = Discipline.objects.filter(is_active=True).order_by() if Discipline.objects.filter(is_active=True).exists() else None
    staffpersons = StaffPerson.objects.filter(is_active=True).order_by()
    audiences = Audience.objects.filter(is_active=True)
    students = Student.objects.filter(is_active=True).order_by()
    groupstudents = GroupStudents.objects.filter(is_active=True).order_by()
    disciplines = Discipline.objects.filter(is_active=True).order_by()
    return {
            'staffpersons': staffpersons,
            'audiences': audiences,
            'students': students,
            'groupstudent': groupstudents,
            'disciplines': disciplines,
    }