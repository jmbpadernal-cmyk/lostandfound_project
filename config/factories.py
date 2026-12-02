from datetime import date

from django.contrib.auth import get_user_model

from reports.models import ItemReport

PASSWORD = 'Test-Pass-12345'


def make_student(email='student@example.com', **extra):
    User = get_user_model()
    full_name = extra.pop('full_name', 'Test Student')
    return User.objects.create_user(
        username=email, email=email, password=PASSWORD, full_name=full_name, **extra)


def make_admin(email='admin@example.com'):
    User = get_user_model()
    return User.objects.create_superuser(
        username=email, email=email, password=PASSWORD, full_name='Test Admin')


def make_report(user, **extra):
    data = dict(
        item_name='Black Wallet', category='accessories', description='A black wallet',
        report_type='lost', date_lost_found=date.today(), location='Library',
        contact_info='0912345678')
    data.update(extra)
    return ItemReport.objects.create(user=user, **data)