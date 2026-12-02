from django import forms
from reports.models import ItemReport

_text = lambda ph: forms.TextInput(attrs={'class': 'form-control', 'placeholder': ph})
_select = lambda: forms.Select(attrs={'class': 'form-select'})


class ReportFilterForm(forms.Form):
    q = forms.CharField(required=False, widget=_text('Search item, description or reporter'))
    report_type = forms.ChoiceField(
        required=False, widget=_select(),
        choices=[('', 'All types')] + list(ItemReport.ReportType.choices))
    category = forms.ChoiceField(
        required=False, widget=_select(),
        choices=[('', 'All categories')] + list(ItemReport.Category.choices))
    status = forms.ChoiceField(
        required=False, widget=_select(),
        choices=[('', 'All statuses')] + list(ItemReport.Status.choices))
    location = forms.CharField(required=False, widget=_text('Location'))