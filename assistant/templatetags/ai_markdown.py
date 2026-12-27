import re

import markdown
import nh3
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

ATTRIBUTES = {tag: set(names) for tag, names in nh3.ALLOWED_ATTRIBUTES.items()}
ATTRIBUTES.setdefault("code", set()).add("class")  # nh3 drops language-* otherwise

INDENTED_CODE = re.compile(r"^([ \t]+)(```[^\n]*\n)(.*?)^[ \t]*```[ \t]*$", re.MULTILINE | re.DOTALL)


def unindent_code(match):
    indent, opening, code = match.groups()
    return opening + re.sub(f"^{indent}", "", code, flags=re.MULTILINE) + "```"


@register.filter
def ai_markdown(text):
    """Turn an assistant reply into safe HTML. Never use it on user messages."""
    # Replies often put code blocks inside numbered steps, but fenced_code only finds
    # blocks at the start of a line. sane_lists keeps the numbering after each block.
    text = INDENTED_CODE.sub(unindent_code, text)
    html = markdown.markdown(text, extensions=["fenced_code", "tables", "sane_lists"])
    # mark_safe is allowed only here, because nh3 has just cleaned the HTML.
    return mark_safe(
        nh3.clean(
            html,
            tags=nh3.ALLOWED_TAGS - {"img"},  # no remote images
            attributes=ATTRIBUTES,
            url_schemes={"http", "https", "mailto"},
        )
    )
