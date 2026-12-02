from functools import wraps
from django.shortcuts import redirect


def student_required(view_func):
    """Only logged-in students. Admins are sent to their dashboard."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/login/?next={request.path}')
        if request.user.is_admin_role:
            return redirect('admin_dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required(view_func):
    """Only logged-in admins. Students are sent back to the student home."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/admin-portal/login/?next={request.path}')
        if not request.user.is_admin_role:
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper