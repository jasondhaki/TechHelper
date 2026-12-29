import re

from django import forms
from django.db import transaction

from config.forms import BootstrapFormMixin, code_input

from .models import Question, Solution, Tag

MAX_TAGS = 5


class CodeFormMixin(BootstrapFormMixin):
    """Keeps the first line's indentation, which Django strips by default."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["code"].strip = False

    def clean_code(self):
        return self.cleaned_data["code"].rstrip()


class QuestionForm(CodeFormMixin, forms.ModelForm):
    tags = forms.CharField(
        required=False,
        max_length=200,
        help_text=f"Up to {MAX_TAGS}, separated by commas. For example: django, forms",
    )
    field_order = ["title", "body", "language", "tags", "code"]

    class Meta:
        model = Question
        fields = ["title", "body", "language", "code"]
        widgets = {"body": forms.Textarea(attrs={"rows": 6}), "code": code_input()}
        help_texts = {
            "title": "Say what goes wrong in one line.",
            "body": "What did you expect, what happened instead, and what have you tried?",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["tags"] = ", ".join(tag.name for tag in self.instance.tags.all())

    def clean_tags(self):
        """Turn "Django, unit tests" into ["django", "unit-tests"]."""
        names = ["-".join(part.lower().split()) for part in self.cleaned_data["tags"].split(",")]
        names = list(dict.fromkeys(name for name in names if name))  # no blanks or repeats
        if len(names) > MAX_TAGS:
            raise forms.ValidationError(f"Use at most {MAX_TAGS} tags.")
        for name in names:
            if len(name) > 30:
                raise forms.ValidationError("Each tag can have at most 30 characters.")
            if not re.fullmatch(r"[a-z0-9.+#-]*[a-z0-9][a-z0-9.+#-]*", name):
                raise forms.ValidationError("Tags can use the letters a to z, numbers and . + # -")
        return names

    def save(self):
        """Save the question and its tags together, or neither."""
        names = self.cleaned_data["tags"]
        with transaction.atomic():
            question = super().save()
            # ignore_conflicts skips the tags that already exist.
            Tag.objects.bulk_create([Tag(name=name) for name in names], ignore_conflicts=True)
            question.tags.set(Tag.objects.filter(name__in=names))
        return question


class SolutionForm(CodeFormMixin, forms.ModelForm):
    class Meta:
        model = Solution
        fields = ["body", "code"]
        widgets = {"body": forms.Textarea(attrs={"rows": 5}), "code": code_input(rows=8)}
