from balance.models import Balance


def create_balance(lesson, student_list, group_list, staffperson, price):
    """ Делаем запись в модели Balance """
    list_for_bulk_create = []
    for student in student_list:
        list_for_bulk_create.append(Balance(
            date_lesson=lesson.date_lesson,
            time_lesson=lesson.time_lesson,
            user=student.name,
            balance=-price * (100 - float(student.discount)) / 100,
            lesson=lesson
        ))
    for group in group_list:
        for user in group.users.all():
            list_for_bulk_create.append(Balance(
                date_lesson=lesson.date_lesson,
                time_lesson=lesson.time_lesson,
                user=user,
                balance=-price * (100 - float(user.student.discount)) / 100,
                lesson=lesson
            ))
    list_for_bulk_create.append(Balance(
        date_lesson=lesson.date_lesson,
        time_lesson=lesson.time_lesson,
        user=staffperson.name,
        balance=(price * len(list_for_bulk_create)) * float(staffperson.salary) / 100,
        lesson=lesson
    ))
    Balance.objects.bulk_create(list_for_bulk_create)
    return True


def update_balance(lesson, student_list, group_list, staffperson, price):
    """ Обновляем записи в таблице Balance """
    Balance.objects.filter(lesson=lesson).delete()
    create_balance(lesson, student_list, group_list, staffperson, price)
    return True


def delete_balance(lesson):
    """ Удаляем записи из таблицы Balance """
    Balance.objects.filter(lesson=lesson).delete()
    return True
