from django import forms

from config.forms import BootstrapFormMixin, code_input

from .models import Question, Solution


class CodeFormMixin(BootstrapFormMixin):
    """Keeps the first line's indentation, which Django strips by default."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["code"].strip = False

    def clean_code(self):
        return self.cleaned_data["code"].rstrip()


class QuestionForm(CodeFormMixin, forms.ModelForm):
    class Meta:
        model = Question
        fields = ["title", "body", "language", "code"]
        widgets = {"body": forms.Textarea(attrs={"rows": 6}), "code": code_input()}
        help_texts = {
            "title": "Say what goes wrong in one line.",
            "body": "What did you expect, what happened instead, and what have you tried?",
        }


class SolutionForm(CodeFormMixin, forms.ModelForm):
    class Meta:
        model = Solution
        fields = ["body", "code"]
        widgets = {"body": forms.Textarea(attrs={"rows": 5}), "code": code_input(rows=8)}
