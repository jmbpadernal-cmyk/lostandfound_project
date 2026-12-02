from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import student_required
from .forms import FoundReportForm, ItemFilterForm, LostReportForm
from .models import ItemReport

ITEMS_PER_PAGE = 9

def _submit_report(request, form_class, report_type, is_found):
    # Pre-fill contact information from the student's profile
    initial = {'contact_info': request.user.contact_number or request.user.email}
    form = form_class(request.POST or None, request.FILES or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        report = form.save(commit=False)       # build the object but don't save yet
        report.user = request.user             # the logged-in student owns it
        report.report_type = report_type       # set by us, not by the user
        report.save()                          # status = Pending (model default)
        messages.success(request, 'Report submitted! It is now waiting for administrator review.')
        return redirect('my_reports')

    return render(request, 'reports/report_form.html', {'form': form, 'is_found': is_found})


@student_required
def report_lost(request):
    return _submit_report(request, LostReportForm, ItemReport.ReportType.LOST, is_found=False)


@student_required
def report_found(request):
    return _submit_report(request, FoundReportForm, ItemReport.ReportType.FOUND, is_found=True)


@student_required
def home(request):
    # Public listings show APPROVED reports only
    items = ItemReport.objects.filter(status=ItemReport.Status.APPROVED)

    form = ItemFilterForm(request.GET or None)
    if form.is_valid():
        data = form.cleaned_data
        if data['q']:
            items = items.filter(
                Q(item_name__icontains=data['q']) | Q(description__icontains=data['q']))
        if data['category']:
            items = items.filter(category=data['category'])
        if data['report_type']:
            items = items.filter(report_type=data['report_type'])
        if data['location']:
            items = items.filter(location__icontains=data['location'])

    page_obj = Paginator(items, ITEMS_PER_PAGE).get_page(request.GET.get('page'))

    # Keep the search/filter values in the page links (everything except "page")
    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'reports/home.html', {
        'form': form,
        'page_obj': page_obj,
        'querystring': params.urlencode(),
        'has_filters': bool(params),
    })


@login_required
def item_detail(request, pk):
    report = get_object_or_404(
        ItemReport.objects.select_related('user'),
        pk=pk
    )

    is_owner = report.user_id == request.user.pk
    is_public = report.status == ItemReport.Status.APPROVED

    if not (is_public or is_owner or request.user.is_admin_role):
        raise Http404  # hides unapproved reports from everyone else

    if request.user.is_admin_role:
        back_url, back_label = 'admin_dashboard', 'Dashboard'
    elif is_owner and not is_public:
        back_url, back_label = 'my_reports', 'My Reports'
    else:
        back_url, back_label = 'home', 'Browse Items'

    return render(request, 'reports/item_detail.html', {
        'report': report,
        'is_owner': is_owner,
        'back_url': back_url,
        'back_label': back_label,
    })

@student_required
def my_reports(request):
    # Only this student's reports (the filter is by the logged-in user)
    mine = ItemReport.objects.filter(user=request.user)

    # How many reports in each status, for the tabs
    counts = dict(mine.order_by().values_list('status').annotate(n=Count('pk')))

    tabs = [('', 'All', mine.count())] + [
        (value, label, counts.get(value, 0)) for value, label in ItemReport.Status.choices
    ]

    current = request.GET.get('status', '')
    if current in ItemReport.Status.values:
        mine = mine.filter(status=current)
    else:
        current = ''

    page_obj = Paginator(mine, 10).get_page(request.GET.get('page'))

    return render(request, 'reports/my_reports.html', {
        'page_obj': page_obj,
        'tabs': tabs,
        'current': current,
    })