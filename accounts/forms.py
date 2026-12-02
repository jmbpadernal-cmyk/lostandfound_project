import re
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create a password'})
    )

    class Meta:
        model = User
        fields = ['full_name', 'email']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Juan Dela Cruz'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@university.edu'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)  # Django's built-in strength rules
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email            # Django needs a username; we reuse the email
        user.role = User.Role.STUDENT         # sign-up can NEVER create an admin
        user.set_password(self.cleaned_data['password'])  # hashes the password
        if commit:
            user.save()
        return user


class _LoginBase(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )


class StudentLoginForm(_LoginBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Student ID or Email'
        self.fields['username'].widget.attrs['placeholder'] = 'Student ID or Email'

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_admin_role:
            raise forms.ValidationError(
                'Administrators must log in through the Admin Portal.', code='not_student'
            )


class AdminLoginForm(_LoginBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Admin ID or Email'
        self.fields['username'].widget.attrs['placeholder'] = 'Admin ID or Email'
        self.fields['password'].label = 'Admin Password'

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_admin_role:
            raise forms.ValidationError(
                'Only authorized administrators can access this portal.', code='not_admin'
            )

class ProfileForm(forms.ModelForm):
    """Used for both students and admins (labels change by role)."""

    class Meta:
        model = User
        fields = ['student_id', 'department', 'contact_number']
        widgets = {
            'student_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2024-00123'}),
            'department': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. College of Computing'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. +63 912 345 6789'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.is_admin_role:
            self.fields['student_id'].label = 'Admin ID'
            self.fields['student_id'].widget.attrs['placeholder'] = 'e.g. ADM-001'
        else:
            self.fields['student_id'].label = 'Student ID'
        self.fields['contact_number'].label = 'Contact Information'
        for name in self.fields:
            self.fields[name].required = True

    def clean_student_id(self):
        value = self.cleaned_data['student_id'].strip()
        clash = User.objects.filter(student_id__iexact=value).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError('This ID is already used by another account.')
        return value

    def clean_contact_number(self):
        value = self.cleaned_data['contact_number'].strip()
        if not re.fullmatch(r'[0-9+\-\s()]{7,20}', value):
            raise forms.ValidationError('Enter a valid contact number (7–20 digits; + - ( ) allowed).')
        return value