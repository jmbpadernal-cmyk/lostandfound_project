import os
import uuid

from django.conf import settings
from django.db import models


def item_image_path(instance, filename):
    """Save uploads under media/items/ with a random safe name."""
    ext = os.path.splitext(filename)[1].lower()
    return f'items/{uuid.uuid4().hex}{ext}'


class ItemReport(models.Model):
    class ReportType(models.TextChoices):
        LOST = 'lost', 'Lost'
        FOUND = 'found', 'Found'

    class Category(models.TextChoices):
        ELECTRONICS = 'electronics', 'Electronics'
        ACCESSORIES = 'accessories', 'Personal Accessories'
        BOTTLES = 'bottles', 'Water Bottles'
        BOOKS = 'books', 'Books & Study Materials'
        KEYS = 'keys', 'Keys'
        JEWELRY = 'jewelry', 'Jewelry'
        CLOTHING = 'clothing', 'Clothing'
        BAGS = 'bags', 'Bags'
        IDS = 'ids', 'IDs & Cards'
        OTHER = 'other', 'Other'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        RESOLVED = 'resolved', 'Resolved'

    # Each report belongs to one user; deleting a user deletes their reports
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reports'
    )
    item_name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField()
    report_type = models.CharField(max_length=5, choices=ReportType.choices)
    date_lost_found = models.DateField()
    location = models.CharField(max_length=200)
    # Found reports only: where the item is being kept right now
    current_location = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to=item_image_path, blank=True)
    contact_info = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    date_submitted = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_submitted']   # newest first

    def __str__(self):
        return f'{self.get_report_type_display()}: {self.item_name}'