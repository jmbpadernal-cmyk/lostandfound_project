from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrStudentIDBackend(ModelBackend):
    """Lets users log in with Email, Student/Admin ID, or username."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if not username or not password:
            return None
        user = User.objects.filter(
            Q(email__iexact=username)
            | Q(student_id__iexact=username)
            | Q(username__iexact=username)
        ).first()
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None