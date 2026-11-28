from django import forms
from .models import Candidate


class CandidateForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = ['code', 'name', 'notes']
        error_messages = {
            'code': {
                'required': 'Kode kandidat wajib diisi.',
                'unique': 'Kode kandidat sudah terdaftar.',
            },
            'name': {
                'required': 'Nama kandidat wajib diisi.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'].widget.attrs.update({'class': 'form-control', 'maxlength': '50', 'required': 'required'})
        self.fields['name'].widget.attrs.update({'class': 'form-control', 'maxlength': '255', 'required': 'required'})
        self.fields['notes'].widget.attrs.update({'class': 'form-control', 'rows': '3', 'maxlength': '500'})
