# farm/forms.py
from django import forms
from decimal import Decimal
from django.core.exceptions import ValidationError
from .models import Customer


def validate_customer_number(value):
    if value and (not value.isdigit() or len(value) != 4):
        raise ValidationError("Customer number must be exactly 4 digits (e.g. 0001).")


# quantity choices in ml
QUANTITY_CHOICES = [
    ("", "Select quantity"),          # empty / placeholder
    ("200", "200 ml"),
    ("300", "300 ml"),
    ("400", "400 ml"),
    ("500", "500 ml"),
    ("600", "600 ml"),
    ("700", "700 ml"),
    ("1000", "1000 ml"),
    ("custom", "Custom (enter manually)"),
]


class CustomerForm(forms.ModelForm):
    customer_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "0001 (leave blank to auto-generate)"
        }),
        validators=[validate_customer_number],
    )

    # NEW: fixed quantity dropdown (in ml)
    fixed_quantity = forms.ChoiceField(
        choices=QUANTITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            "class": "form-control",
            "id": "id_fixed_quantity",
        }),
    )

    # NEW: custom quantity input (in ml)
    custom_quantity = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=6,
        decimal_places=0,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "id": "id_custom_quantity",
            "placeholder": "Enter custom quantity in ml (e.g. 1200)",
        }),
    )

    # The key fix: Explicitly define quantity_of_milk on the form.
    # This prevents the ModelForm from creating its own required FloatField.
    # We make it not required and hidden, so our clean() method can populate it.
    quantity_of_milk = forms.FloatField(
        required=False, widget=forms.HiddenInput()
    )

    class Meta:
        model = Customer
        fields = ["customer_number", "name", "phone", "location", "quantity_of_milk"]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Full name"
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Phone number"
            }),
            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Location / Address"
            }),
            # The widget is now defined on the field itself, so this is not needed.
        }

    def clean(self):
        cleaned = super().clean()

        fixed = cleaned.get("fixed_quantity")
        custom = cleaned.get("custom_quantity")

        # Decide the final quantity_of_milk (in litres) using fixed/custom
        if fixed == "custom":
            # custom mode
            if not custom:
                self.add_error("custom_quantity", "Please enter a custom quantity in ml.")
                # If custom is required but not provided, don't proceed with quantity_of_milk
                if "quantity_of_milk" in cleaned:
                    del cleaned["quantity_of_milk"]
            else:
                # convert ml → litres
                cleaned["quantity_of_milk"] = Decimal(custom) 
        elif fixed: # This handles cases where a fixed quantity (e.g., "200", "500") is selected.
            # fixed mode
            cleaned["quantity_of_milk"] = Decimal(fixed) 
        else: # This handles the case where nothing is selected (fixed is "" or None)
            # fixed mode
            self.add_error("fixed_quantity", "Please select a quantity or choose 'Custom'.")
            if "quantity_of_milk" in cleaned:
                del cleaned["quantity_of_milk"]

        return cleaned
