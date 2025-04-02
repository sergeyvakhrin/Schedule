from balance.models import Balance
from mailing.models import Student


def create_balance(self):
    """ Делаем запись в модели Balance """
    student_list = self.object.student.all()
    group_list = self.object.groupstudents.all()
    staffperson = self.object.staffPerson
    price = self.object.price

    list_for_bulk_create = []
    for student in student_list:
        list_for_bulk_create.append(Balance(
            user=student.name,
            balance=-price * (100 - float(student.discount)) / 100,
            lesson=self.object
        ))
    for group in group_list:
        for user in group.users.all():
            list_for_bulk_create.append(Balance(
                user=user,
                balance=-price * (100 - float(user.student.discount)) / 100,
                lesson=self.object
            ))
    list_for_bulk_create.append(Balance(
        user=staffperson.name,
        balance=(price * len(list_for_bulk_create)) * float(staffperson.salary) / 100,
        lesson=self.object
    ))
    Balance.objects.bulk_create(list_for_bulk_create)
    return True
