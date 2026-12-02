from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.contrib.auth import get_user_model

from .decorators import admin_required, student_required
from .forms import AdminLoginForm, ProfileForm, RegisterForm, StudentLoginForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard' if request.user.is_admin_role else 'home')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user, backend='accounts.backends.EmailOrStudentIDBackend')
        messages.success(request, 'Account created. Welcome!')
        return redirect('home')
    return render(request, 'accounts/register.html', {'form': form})


class StudentLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = StudentLoginForm
    redirect_authenticated_user = True


class AdminLoginView(LoginView):
    template_name = 'accounts/admin_login.html'
    authentication_form = AdminLoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or reverse('admin_dashboard')

# ---------------- Profile pages ----------------
def _show_profile(request, is_admin):
    return render(request, 'accounts/profile.html', {
        'is_admin': is_admin,
        'edit_url': reverse('admin_edit_profile' if is_admin else 'edit_profile'),
        'back_url': reverse('admin_dashboard' if is_admin else 'home'),
    })


def _edit_profile(request, is_admin):
    profile_url = reverse('admin_profile' if is_admin else 'profile')
    # Load a fresh copy so a failed form doesn't change the name/ID shown in the navbar
    person = get_user_model().objects.get(pk=request.user.pk)
    form = ProfileForm(request.POST or None, instance=person)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect(profile_url)
    return render(request, 'accounts/edit_profile.html', {
        'form': form, 'is_admin': is_admin, 'back_url': profile_url,
    })


@student_required
def profile_view(request):
    return _show_profile(request, is_admin=False)


@student_required
def edit_profile_view(request):
    return _edit_profile(request, is_admin=False)


@admin_required
def admin_profile_view(request):
    return _show_profile(request, is_admin=True)


@admin_required
def admin_edit_profile_view(request):
    return _edit_profile(request, is_admin=True)