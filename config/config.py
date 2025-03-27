from mailing.models import Organization


def get_email_settings():
    EMAIL_ = Organization.objects.all()[0]
    return {
            'EMAIL_HOST_Organization': EMAIL_.EMAIL_HOST_Organization,
            'EMAIL_PORT_Organization': EMAIL_.EMAIL_PORT_Organization,
            'EMAIL_HOST_USER_Organization': EMAIL_.EMAIL_HOST_USER_Organization,
            'EMAIL_HOST_PASSWORD_Organization': EMAIL_.EMAIL_HOST_PASSWORD_Organization,
            'EMAIL_USE_SSL_Organization': EMAIL_.EMAIL_USE_SSL_Organization
          }


# EMAIL_HOST=smtp.mail.ru
# EMAIL_PORT=465
# EMAIL_HOST_USER=vakhrin.sv@mail.ru
# EMAIL_HOST_PASSWORD=wqgdz8ejjkg1qGafNTKP
# EMAIL_USE_SSL=True
