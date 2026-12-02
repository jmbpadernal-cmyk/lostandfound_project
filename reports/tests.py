import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from config.factories import make_admin, make_report, make_student
from .models import ItemReport

TEMP_MEDIA = tempfile.mkdtemp()   # uploads during tests go here, not into your real media/


def make_image(fmt='PNG', name='photo.png'):
    buf = io.BytesIO()
    Image.new('RGB', (10, 10), 'red').save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=f'image/{fmt.lower()}')


def lost_data(**overrides):
    data = {
        'item_name': 'Blue Umbrella', 'category': 'other', 'description': 'Large blue umbrella',
        'date_lost_found': timezone.localdate().isoformat(),
        'location': 'Canteen', 'contact_info': '0912 345 6789',
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ReportSubmissionTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.student = make_student()
        self.client.force_login(self.student)

    def test_lost_report_saved_as_pending_for_logged_in_student(self):
        resp = self.client.post(reverse('report_lost'), lost_data())
        self.assertRedirects(resp, reverse('my_reports'), fetch_redirect_response=False)
        report = ItemReport.objects.get()
        self.assertEqual(report.user, self.student)
        self.assertEqual(report.report_type, 'lost')
        self.assertEqual(report.status, 'pending')

    def test_student_cannot_set_status_type_or_owner(self):
        other = make_student('other@example.com')
        self.client.post(reverse('report_lost'),
                         lost_data(status='approved', report_type='found', user=other.pk))
        report = ItemReport.objects.get()
        self.assertEqual(report.status, 'pending')
        self.assertEqual(report.report_type, 'lost')
        self.assertEqual(report.user, self.student)

    def test_future_date_rejected(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        resp = self.client.post(reverse('report_lost'), lost_data(date_lost_found=tomorrow))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ItemReport.objects.count(), 0)

    def test_valid_png_is_uploaded(self):
        self.client.post(reverse('report_lost'), lost_data(image=make_image()))
        self.assertTrue(ItemReport.objects.get().image)

    def test_text_file_renamed_to_jpg_rejected(self):
        fake = SimpleUploadedFile('fake.jpg', b'this is not an image', content_type='image/jpeg')
        resp = self.client.post(reverse('report_lost'), lost_data(image=fake))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ItemReport.objects.count(), 0)

    def test_gif_rejected(self):
        resp = self.client.post(reverse('report_lost'),
                                lost_data(image=make_image('GIF', 'anim.gif')))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ItemReport.objects.count(), 0)

    def test_found_report_requires_current_location(self):
        resp = self.client.post(reverse('report_found'), lost_data())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ItemReport.objects.count(), 0)
        resp = self.client.post(reverse('report_found'),
                                lost_data(current_location='Library desk'))
        self.assertRedirects(resp, reverse('my_reports'), fetch_redirect_response=False)
        self.assertEqual(ItemReport.objects.get().report_type, 'found')


class VisibilityTests(TestCase):
    def setUp(self):
        self.alice = make_student('alice@example.com', full_name='Alice')
        self.bob = make_student('bob@example.com', full_name='Bob')
        self.admin = make_admin()

    def test_home_shows_only_approved_reports(self):
        make_report(self.alice, item_name='Zebra Notebook', status='approved')
        make_report(self.alice, item_name='Secret Pending Item', status='pending')
        make_report(self.alice, item_name='Rejected Gadget', status='rejected')
        make_report(self.alice, item_name='Resolved Gizmo', status='resolved')
        self.client.force_login(self.bob)
        resp = self.client.get(reverse('home'))
        self.assertContains(resp, 'Zebra Notebook')
        for hidden in ('Secret Pending Item', 'Rejected Gadget', 'Resolved Gizmo'):
            self.assertNotContains(resp, hidden)

    def test_pending_detail_hidden_from_other_students(self):
        report = make_report(self.alice, status='pending')
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse('item_detail', args=[report.pk])).status_code, 404)

    def test_pending_detail_visible_to_owner(self):
        report = make_report(self.alice, status='pending')
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse('item_detail', args=[report.pk])).status_code, 200)

    def test_pending_detail_visible_to_admin(self):
        report = make_report(self.alice, status='pending')
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('item_detail', args=[report.pk])).status_code, 200)

    def test_my_reports_shows_only_own_reports(self):
        make_report(self.alice, item_name='Alice Laptop')
        make_report(self.bob, item_name='Bob Camera')
        self.client.force_login(self.alice)
        resp = self.client.get(reverse('my_reports'))
        self.assertContains(resp, 'Alice Laptop')
        self.assertNotContains(resp, 'Bob Camera')

    def test_search_filters_listings(self):
        make_report(self.alice, item_name='Zebra Notebook', status='approved')
        make_report(self.alice, item_name='Yak Charger', status='approved')
        self.client.force_login(self.bob)
        resp = self.client.get(reverse('home'), {'q': 'zebra'})
        self.assertContains(resp, 'Zebra Notebook')
        self.assertNotContains(resp, 'Yak Charger')

    def test_type_filter_on_listings(self):
        make_report(self.alice, item_name='Zebra Notebook', report_type='lost', status='approved')
        make_report(self.alice, item_name='Yak Charger', report_type='found', status='approved')
        self.client.force_login(self.bob)
        resp = self.client.get(reverse('home'), {'report_type': 'found'})
        self.assertContains(resp, 'Yak Charger')
        self.assertNotContains(resp, 'Zebra Notebook')