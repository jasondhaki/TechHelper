from django import forms
from django.conf import settings

from config.forms import BootstrapFormMixin

from .models import PointRequest


class PointRequestForm(BootstrapFormMixin, forms.ModelForm):
    amount = forms.IntegerField(
        min_value=1, max_value=settings.MAX_POINT_REQUEST, help_text=f"From 1 to {settings.MAX_POINT_REQUEST} points."
    )

    class Meta:
        model = PointRequest
        fields = ["amount", "reason"]
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"reason": "A staff member reads this before deciding."}
