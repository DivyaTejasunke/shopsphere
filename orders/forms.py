from django import forms
from .models import Order, ShippingAddress


class ShippingAddressForm(forms.ModelForm):
    class Meta:
        model = ShippingAddress
        fields = [
            "full_name", "phone_number", "address_line1", "address_line2",
            "city", "state", "postal_code", "country",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name", "required": True}),
            "phone_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone number", "required": True}),
            "address_line1": forms.TextInput(attrs={"class": "form-control", "placeholder": "Street address", "required": True}),
            "address_line2": forms.TextInput(attrs={"class": "form-control", "placeholder": "Apartment, suite, etc. (optional)"}),
            "city": forms.TextInput(attrs={"class": "form-control", "placeholder": "City", "required": True}),
            "state": forms.TextInput(attrs={"class": "form-control", "placeholder": "State / Province", "required": True}),
            "postal_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "Postal code", "required": True}),
            "country": forms.TextInput(attrs={"class": "form-control", "placeholder": "Country", "required": True}),
        }


class CheckoutForm(ShippingAddressForm):
    payment_method = forms.ChoiceField(
        choices=Order.PaymentMethod.choices,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
        initial=Order.PaymentMethod.CREDIT_CARD,
    )
    customer_note = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Delivery instructions (optional)"}),
    )

    class Meta(ShippingAddressForm.Meta):
        fields = ShippingAddressForm.Meta.fields
