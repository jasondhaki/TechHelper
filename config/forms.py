from django import forms


class BootstrapFormMixin:
    """Adds Bootstrap's CSS class to every field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            is_select = isinstance(field.widget, forms.Select)
            css = "form-select" if is_select else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} {css}".strip()


def code_input(rows=12):
    """A textarea suited to source code."""
    return forms.Textarea(attrs={"class": "code-input", "rows": rows, "spellcheck": "false"})
