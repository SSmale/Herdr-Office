"""Takes anything shaped like a GitHub token out of text before it is written to a report, note, history or message."""
import os
import re

SHAPES = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")


def clean(text):
    """The text with each token-shaped string, and the value of GH_TOKEN if this process has one, replaced."""
    text = SHAPES.sub("[token removed]", text)
    held = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    return text.replace(held, "[token removed]") if len(held) >= 8 else text
