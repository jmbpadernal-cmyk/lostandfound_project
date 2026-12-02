from django import forms
from django.utils import timezone

from .models import ItemReport

MAX_IMAGE_MB = 5


class BaseReportForm(forms.ModelForm):
    class Meta:
        model = ItemReport
        fields = ['item_name', 'category', 'description', 'date_lost_found',
                  'location', 'image', 'contact_info']
        widgets = {
            'item_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Silver Ring'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date_lost_found': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'd-none', 'accept': 'image/png,image/jpeg', 'id': 'id_image'}),
            'contact_info': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number or email'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].choices = [('', 'Select Category')] + list(ItemReport.Category.choices)
        self.fields['contact_info'].label = 'Contact Information'
        self.fields['image'].label = 'Upload Image (Optional)'
        # The browser's date picker won't allow future dates
        self.fields['date_lost_found'].widget.attrs['max'] = timezone.localdate().isoformat()

    def clean_item_name(self):
        return self.cleaned_data['item_name'].strip()

    def clean_date_lost_found(self):
        value = self.cleaned_data['date_lost_found']
        if value > timezone.localdate():
            raise forms.ValidationError('The date cannot be in the future.')
        return value

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if image.size > MAX_IMAGE_MB * 1024 * 1024:
                raise forms.ValidationError(f'Image is too large. Maximum size is {MAX_IMAGE_MB}MB.')
            # Django/Pillow has already confirmed it is a real image; check the format too
            fmt = getattr(getattr(image, 'image', None), 'format', None)
            if fmt not in ('JPEG', 'PNG'):
                raise forms.ValidationError('Only JPG or PNG images are allowed.')
        return image


class LostReportForm(BaseReportForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].widget.attrs['placeholder'] = (
            'Describe the item: colour, brand, size, marks, and anything that helps identify it.')
        self.fields['date_lost_found'].label = 'Date Lost'
        self.fields['location'].label = 'Location Lost'
        self.fields['location'].widget.attrs['placeholder'] = 'e.g. Central Library, 2nd floor'


class FoundReportForm(BaseReportForm):
    class Meta(BaseReportForm.Meta):
        fields = BaseReportForm.Meta.fields + ['current_location']
        widgets = {
            **BaseReportForm.Meta.widgets,
            'current_location': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': 'e.g. Deposited at Library Reception desk'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].widget.attrs['placeholder'] = (
            'Describe the physical condition. Avoid listing critical secrets '
            '(e.g. password hints) to prevent false claims.')
        self.fields['date_lost_found'].label = 'Date Found'
        self.fields['location'].label = 'Location Found'
        self.fields['location'].widget.attrs['placeholder'] = 'e.g. Near Science Lab fountain'
        self.fields['current_location'].label = 'Current Item Location'
        self.fields['current_location'].required = True   # required on found reports (per Figma)

class ItemFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search by keyword, brand, color...'}))
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All categories')] + list(ItemReport.Category.choices),
        widget=forms.Select(attrs={'class': 'form-select'}))
    report_type = forms.ChoiceField(
        required=False,
        choices=[('', 'Lost & Found')] + list(ItemReport.ReportType.choices),
        widget=forms.Select(attrs={'class': 'form-select'}))
    location = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Location'}))