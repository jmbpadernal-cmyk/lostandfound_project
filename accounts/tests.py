from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from config.factories import PASSWORD, make_admin, make_student

User = get_user_model()


class RegistrationTests(TestCase):
    def post_register(self, **overrides):
        data = {'full_name': 'Ana Cruz', 'email': 'ana@example.com', 'password': 'Lost&Found2026!'}
        data.update(overrides)
        return self.client.post(reverse('register'), data)

    def test_register_creates_student_with_hashed_password(self):
        resp = self.post_register()
        self.assertRedirects(resp, reverse('home'), fetch_redirect_response=False)
        user = User.objects.get(email='ana@example.com')
        self.assertEqual(user.role, 'student')
        self.assertNotEqual(user.password, 'Lost&Found2026!')       # never plain text
        self.assertTrue(user.check_password('Lost&Found2026!'))

    def test_register_cannot_create_admin(self):
        self.post_register(role='admin', is_staff='on', is_superuser='on')
        user = User.objects.get(email='ana@example.com')
        self.assertEqual(user.role, 'student')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_duplicate_email_rejected(self):
        make_student('ana@example.com')
        resp = self.post_register(email='Ana@Example.com')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact='ana@example.com').count(), 1)

    def test_weak_password_rejected(self):
        resp = self.post_register(password='123')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.count(), 0)


class LoginTests(TestCase):
    def setUp(self):
        self.student = make_student('stu@example.com', student_id='2024-0001')
        self.admin = make_admin('boss@example.com')

    def test_student_logs_in_with_email(self):
        resp = self.client.post(reverse('login'), {'username': 'stu@example.com', 'password': PASSWORD})
        self.assertRedirects(resp, reverse('home'), fetch_redirect_response=False)

    def test_student_logs_in_with_student_id(self):
        resp = self.client.post(reverse('login'), {'username': '2024-0001', 'password': PASSWORD})
        self.assertRedirects(resp, reverse('home'), fetch_redirect_response=False)

    def test_wrong_password_rejected(self):
        resp = self.client.post(reverse('login'), {'username': 'stu@example.com', 'password': 'nope'})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_admin_blocked_from_student_login(self):
        resp = self.client.post(reverse('login'), {'username': 'boss@example.com', 'password': PASSWORD})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_student_blocked_from_admin_login(self):
        resp = self.client.post(reverse('admin_login'), {'username': 'stu@example.com', 'password': PASSWORD})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_admin_logs_in_through_portal(self):
        resp = self.client.post(reverse('admin_login'), {'username': 'boss@example.com', 'password': PASSWORD})
        self.assertRedirects(resp, reverse('admin_dashboard'), fetch_redirect_response=False)


class AccessControlTests(TestCase):
    STUDENT_PAGES = ['home', 'profile', 'edit_profile', 'my_reports', 'report_lost', 'report_found']
    ADMIN_PAGES = ['admin_dashboard', 'admin_reports', 'admin_lost', 'admin_found',
                   'admin_profile', 'admin_edit_profile']

    def setUp(self):
        self.student = make_student()
        self.admin = make_admin()

    def test_anonymous_redirected_to_student_login(self):
        for name in self.STUDENT_PAGES:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, name)
            self.assertTrue(resp.url.startswith('/login/'), name)

    def test_anonymous_redirected_to_admin_login(self):
        for name in self.ADMIN_PAGES:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, name)
            self.assertTrue(resp.url.startswith('/admin-portal/login/'), name)

    def test_student_blocked_from_admin_pages(self):
        self.client.force_login(self.student)
        for name in self.ADMIN_PAGES:
            resp = self.client.get(reverse(name))
            self.assertRedirects(resp, reverse('home'), fetch_redirect_response=False, msg_prefix=name)

    def test_admin_blocked_from_student_pages(self):
        self.client.force_login(self.admin)
        for name in self.STUDENT_PAGES:
            resp = self.client.get(reverse(name))
            self.assertRedirects(resp, reverse('admin_dashboard'),
                                 fetch_redirect_response=False, msg_prefix=name)


class ProfileTests(TestCase):
    def setUp(self):
        self.student = make_student()
        self.client.force_login(self.student)

    def valid_data(self, **overrides):
        data = {'student_id': '2024-00123', 'department': 'Computing', 'contact_number': '+63 912 345 6789'}
        data.update(overrides)
        return data

    def test_profile_update_saves(self):
        resp = self.client.post(reverse('edit_profile'), self.valid_data())
        self.assertRedirects(resp, reverse('profile'), fetch_redirect_response=False)
        self.student.refresh_from_db()
        self.assertEqual(self.student.student_id, '2024-00123')
        self.assertEqual(self.student.department, 'Computing')

    def test_duplicate_student_id_rejected(self):
        make_student('other@example.com', student_id='S-1')
        resp = self.client.post(reverse('edit_profile'), self.valid_data(student_id='s-1'))
        self.assertEqual(resp.status_code, 200)
        self.student.refresh_from_db()
        self.assertIsNone(self.student.student_id)

    def test_invalid_contact_rejected(self):
        resp = self.client.post(reverse('edit_profile'), self.valid_data(contact_number='abc'))
        self.assertEqual(resp.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.contact_number, '')