from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "first_name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = ""
        self.fields["first_name"].required = True

    def save(self, commit=True):
        user = super().save()
        # create the customer profile
        Profile.objects.create(user=user, role="customer")
        return user