from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import modelformset_factory
from localflavor.us.forms import USZipCodeField

from .models import Item, Month, Profile


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = ""
        self.fields["first_name"].required = True
        # email is needed for forgot password
        self.fields["email"].required = True

    def save(self, commit=True):
        user = super().save()
        # create the customer profile
        Profile.objects.create(user=user, role="customer")
        return user


class AddressForm(forms.Form):
    street = forms.CharField(max_length=120)
    city = forms.CharField(max_length=60)
    zip_code = USZipCodeField(label="ZIP code")

    def full_address(self):
        data = self.cleaned_data
        return f"{data['street']}, {data['city']}, {data['zip_code']}"


class MonthForm(forms.ModelForm):
    class Meta:
        model = Month
        fields = ["fuel_price", "mpg", "loader_pay", "driver_pay"]


StockFormSet = modelformset_factory(Item, fields=["wholesaler_stock"], extra=0)
