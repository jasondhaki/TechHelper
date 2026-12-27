from django import forms
from django.conf import settings

from config.forms import BootstrapFormMixin


class MessageField(forms.CharField):
    def to_python(self, value):
        # Browsers count a new line as 1 character but send 2 (CRLF).
        # Fix that before the length check, or a full-length message is refused.
        return super().to_python(value.replace("\r\n", "\n") if value else value)


class MessageForm(BootstrapFormMixin, forms.Form):
    text = MessageField(
        label="Your message",
        max_length=settings.AI_MAX_MESSAGE_CHARS,
        widget=forms.Textarea(attrs={"rows": 6, "data-counter": True}),
        help_text="Don't paste passwords, keys or private code. "
        "Google may use what you send to improve its products.",
    )
