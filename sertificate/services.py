from config.settings import TOKEN_SERTIFICATE_SIZE
from sertificate.models import Sertificate
import secrets


def generation_sertificate(obj):
    """ Генерация 9 шт сертификатов """
    obj_list = []
    for i in range(9):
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

