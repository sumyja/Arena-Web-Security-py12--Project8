import re

from django import forms

from .models import Registration, Workshop


class RegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = ("full_name", "email", "phone", "workshop", "message")
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "e.g. Nadia Rahman"}),
            "email": forms.EmailInput(attrs={"placeholder": "e.g. nadia@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "e.g. +880 1711-000111"}),
            "message": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Optional notes or background"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["workshop"].queryset = Workshop.objects.filter(registration_open=True)
        self.fields["workshop"].empty_label = "Select an open workshop"
        self.fields["full_name"].required = True
        self.fields["email"].required = True
        self.fields["phone"].required = True
        self.fields["message"].required = False

    def clean_full_name(self):
        name = (self.cleaned_data.get("full_name") or "").strip()
        if not name:
            raise forms.ValidationError("Full name is required.")
        return name

    def clean_phone(self):
        phone = (self.cleaned_data.get("phone") or "").strip()
        if not phone or not re.search(r"\d", phone) or len(phone) < 5:
            raise forms.ValidationError("Enter a valid phone number.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        if "workshop" in self.errors and self.is_bound:
            raw_id = self.data.get(self.add_prefix("workshop"))
            if raw_id:
                try:
                    closed_ws = Workshop.objects.get(
                        pk=int(raw_id),
                        registration_open=False,
                    )
                except (ValueError, TypeError, Workshop.DoesNotExist):
                    closed_ws = None
                if closed_ws is not None:
                    self.errors["workshop"] = self.error_class(
                        [f"Registration for '{closed_ws.title}' ({closed_ws.code}) is closed."]
                    )

        workshop = cleaned_data.get("workshop")
        if workshop is not None and not workshop.registration_open:
            self.add_error(
                "workshop",
                f"Registration for '{workshop.title}' ({workshop.code}) is closed.",
            )
        return cleaned_data


class RegistrationStatusForm(forms.Form):
    registration_id = forms.CharField(
        required=False,
        label="Registration ID",
        widget=forms.TextInput(attrs={"placeholder": "e.g. REG-A7C9D2F1"}),
    )

    def clean_registration_id(self):
        raw = (self.cleaned_data.get("registration_id") or "").strip().upper()
        if not raw:
            raise forms.ValidationError("Please enter your registration ID.")
        if not re.fullmatch(r"REG-[0-9A-F]{8}", raw):
            raise forms.ValidationError(
                "Invalid reference format. Expected REG-XXXXXXXX (8 hexadecimal characters)."
            )
        return raw
