from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from config.forms import BootstrapFormMixin

from .models import User


class SignupForm(BootstrapFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ["username"]


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["bio", "expertise"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}
