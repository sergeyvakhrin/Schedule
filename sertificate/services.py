from balance.models import ConfigSchool
from config.settings import TOKEN_SERTIFICATE_SIZE
from sertificate.models import Sertificate
import secrets


def generation_sertificate(obj):
    """ Генерация 9 шт сертификатов """
    configschool = ConfigSchool.objects.all().first()
    quantity = configschool.sertificate_reneration - 1 if configschool else 9

    obj_list = []
    for i in range(quantity):
        token = secrets.token_hex(TOKEN_SERTIFICATE_SIZE)
        obj_list.append(Sertificate(
            name=obj.name,
            image=obj.image,
            description=obj.description,
            token=token,
            summa=obj.summa
        ))
    Sertificate.objects.bulk_create(obj_list)
    return True

