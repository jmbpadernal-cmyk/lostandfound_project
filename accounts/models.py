from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """One user table for both students and administrators."""

    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        ADMIN = 'admin', 'Administrator'

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    # Used as the Student ID for students and the Admin ID for admins.
    # null=True so many users can leave it empty without clashing on "unique".
    student_id = models.CharField(
        'Student / Admin ID', max_length=30, unique=True, null=True, blank=True
    )
    department = models.CharField(max_length=100, blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)

    # Asked for when you run "createsuperuser"
    REQUIRED_FIELDS = ['email', 'full_name']

    def save(self, *args, **kwargs):
        # Anyone created with createsuperuser automatically becomes an admin.
        if self.is_superuser:
            self.role = self.Role.ADMIN
            self.is_staff = True
        super().save(*args, **kwargs)

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    @property
    def is_student_role(self):
        return self.role == self.Role.STUDENT

    def __str__(self):
        return f'{self.full_name} ({self.get_role_display()})'