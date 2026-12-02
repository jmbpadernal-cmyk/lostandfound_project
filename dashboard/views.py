from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required
from reports.models import ItemReport
from .forms import ReportFilterForm

Status = ItemReport.Status

# action name -> (new status, statuses it may be applied FROM)
TRANSITIONS = {
    'approve': (Status.APPROVED, {Status.PENDING, Status.REJECTED, Status.RESOLVED}),
    'reject': (Status.REJECTED, {Status.PENDING, Status.APPROVED}),
    'resolve': (Status.RESOLVED, {Status.APPROVED}),
}

PAGE_TITLES = {
    'lost': 'Lost Item Management',
    'found': 'Found Item Management',
    None: 'All Reports',
}


def _safe_next(request):
    """Go back to the page the admin came from, but only if it is on our own site."""
    target = request.POST.get('next', '')
    if target and url_has_allowed_host_and_scheme(
            target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return target
    return reverse('admin_dashboard')


@admin_required
def dashboard_home(request):
    reports = ItemReport.objects
    s = reports.aggregate(
        lost=Count('pk', filter=Q(report_type='lost')),
        found=Count('pk', filter=Q(report_type='found')),
        pending=Count('pk', filter=Q(status=Status.PENDING)),
        approved=Count('pk', filter=Q(status=Status.APPROVED)),
        rejected=Count('pk', filter=Q(status=Status.REJECTED)),
        resolved=Count('pk', filter=Q(status=Status.RESOLVED)),
    )
    all_url = reverse('admin_reports')
    stat_cards = [
        ('Total Lost Reports', s['lost'], reverse('admin_lost'), 'bi-search', 'lost'),
        ('Total Found Reports', s['found'], reverse('admin_found'), 'bi-box-seam', 'found'),
        ('Pending Reports', s['pending'], f'{all_url}?status=pending', 'bi-hourglass-split', 'pending'),
        ('Approved Reports', s['approved'], f'{all_url}?status=approved', 'bi-check-circle', 'approved'),
        ('Rejected Reports', s['rejected'], f'{all_url}?status=rejected', 'bi-x-circle', 'rejected'),
        ('Resolved Items', s['resolved'], f'{all_url}?status=resolved', 'bi-patch-check', 'resolved'),
    ]
    recent = reports.select_related('user')[:8]
    return render(request, 'dashboard/home.html', {
        'stat_cards': stat_cards,
        'recent': recent,
        'pending_count': s['pending'],
    })


@admin_required
def manage_reports(request, report_type=None):
    reports = ItemReport.objects.select_related('user')
    if report_type:
        reports = reports.filter(report_type=report_type)

    form = ReportFilterForm(request.GET or None)
    if form.is_valid():
        d = form.cleaned_data
        if d['q']:
            reports = reports.filter(
                Q(item_name__icontains=d['q']) | Q(description__icontains=d['q'])
                | Q(user__full_name__icontains=d['q']) | Q(user__email__icontains=d['q']))
        if d['report_type'] and not report_type:
            reports = reports.filter(report_type=d['report_type'])
        if d['category']:
            reports = reports.filter(category=d['category'])
        if d['status']:
            reports = reports.filter(status=d['status'])
        if d['location']:
            reports = reports.filter(location__icontains=d['location'])

    page_obj = Paginator(reports, 15).get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'dashboard/manage.html', {
        'title': PAGE_TITLES[report_type],
        'form': form,
        'page_obj': page_obj,
        'querystring': params.urlencode(),
        'has_filters': bool(params),
        'show_type_filter': report_type is None,
    })


@admin_required
@require_POST
def change_status(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    action = request.POST.get('action')

    if action not in TRANSITIONS:
        messages.error(request, 'Unknown action.')
    else:
        new_status, allowed_from = TRANSITIONS[action]
        if report.status in allowed_from:
            report.status = new_status
            report.save(update_fields=['status', 'date_updated'])
            messages.success(request, f'"{report.item_name}" is now {report.get_status_display()}.')
        else:
            messages.error(
                request, f'Cannot {action} a report that is {report.get_status_display()}.')
    return redirect(_safe_next(request))


@admin_required
@require_POST
def delete_report(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    name = report.item_name
    if report.image:
        report.image.delete(save=False)   # remove the picture file from media/
    report.delete()
    messages.success(request, f'"{name}" was deleted.')
    return redirect(_safe_next(request))