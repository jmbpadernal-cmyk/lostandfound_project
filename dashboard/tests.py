from django.test import TestCase
from django.urls import reverse

from config.factories import make_admin, make_report, make_student
from reports.models import ItemReport


class DashboardTests(TestCase):
    def setUp(self):
        self.student = make_student()
        self.admin = make_admin()

    def change(self, report, action, **extra):
        return self.client.post(reverse('report_status', args=[report.pk]),
                                {'action': action, **extra})

    def test_student_cannot_approve_reports(self):
        report = make_report(self.student, status='pending')
        self.client.force_login(self.student)
        resp = self.change(report, 'approve')
        self.assertRedirects(resp, reverse('home'), fetch_redirect_response=False)
        report.refresh_from_db()
        self.assertEqual(report.status, 'pending')

    def test_student_cannot_delete_reports(self):
        report = make_report(self.student)
        self.client.force_login(self.student)
        self.client.post(reverse('report_delete', args=[report.pk]))
        self.assertTrue(ItemReport.objects.filter(pk=report.pk).exists())

    def test_admin_can_approve_pending_report(self):
        report = make_report(self.student, status='pending')
        self.client.force_login(self.admin)
        resp = self.change(report, 'approve')
        self.assertRedirects(resp, reverse('admin_dashboard'), fetch_redirect_response=False)
        report.refresh_from_db()
        self.assertEqual(report.status, 'approved')

    def test_admin_can_reject_then_resolve_rules(self):
        report = make_report(self.student, status='approved')
        self.client.force_login(self.admin)
        self.change(report, 'resolve')
        report.refresh_from_db()
        self.assertEqual(report.status, 'resolved')
        self.change(report, 'reject')           # not allowed from resolved
        report.refresh_from_db()
        self.assertEqual(report.status, 'resolved')

    def test_cannot_resolve_a_pending_report(self):
        report = make_report(self.student, status='pending')
        self.client.force_login(self.admin)
        self.change(report, 'resolve')
        report.refresh_from_db()
        self.assertEqual(report.status, 'pending')

    def test_status_url_rejects_get_requests(self):
        report = make_report(self.student)
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('report_status', args=[report.pk]))
        self.assertEqual(resp.status_code, 405)

    def test_status_change_ignores_foreign_next_url(self):
        report = make_report(self.student, status='pending')
        self.client.force_login(self.admin)
        resp = self.change(report, 'approve', next='https://evil.example/')
        self.assertRedirects(resp, reverse('admin_dashboard'), fetch_redirect_response=False)

    def test_admin_can_delete_report(self):
        report = make_report(self.student)
        self.client.force_login(self.admin)
        self.client.post(reverse('report_delete', args=[report.pk]))
        self.assertFalse(ItemReport.objects.filter(pk=report.pk).exists())

    def test_dashboard_statistics(self):
        make_report(self.student, report_type='lost', status='pending')
        make_report(self.student, report_type='lost', status='approved')
        make_report(self.student, report_type='found', status='resolved')
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('admin_dashboard'))
        values = {label: value for label, value, *_ in resp.context['stat_cards']}
        self.assertEqual(values['Total Lost Reports'], 2)
        self.assertEqual(values['Total Found Reports'], 1)
        self.assertEqual(values['Pending Reports'], 1)
        self.assertEqual(values['Approved Reports'], 1)
        self.assertEqual(values['Rejected Reports'], 0)
        self.assertEqual(values['Resolved Items'], 1)