"""Relative file paths in a report that exist nowhere the human can open them (FA-033)."""
import hashlib
import json
import re

# a word with a "/" and an extension, or one that starts factory/ or docs/; not a URL, not absolute or ~
PATH = re.compile(r"(?<![\w/.:~@-])(?:(?:factory|docs)/[\w./-]*\w|[\w.-]+(?:/[\w.-]+)+\.[A-Za-z]\w{0,5})(?![\w/])")


def unresolved(text, roots):
    """The relative paths in text that are no file under any of roots (absolute paths and URLs are never listed)."""
    out = []
    for match in PATH.finditer(text):
        path = match[0].rstrip(".")
        if path.startswith("..") or any((root / path).exists() for root in roots):
            continue
        if path not in out:
            out.append(path)
    return out


def refused_once(state, texts, roots):
    """'write the full path of <path>' for each missing one not refused before; sent again unchanged, it passes."""
    file = state / "refused.json"
    refused = json.loads(file.read_text()) if file.exists() else []
    said, new = [], []
    for text in texts:
        key = hashlib.sha1(("path:" + text).encode()).hexdigest()
        missing = unresolved(text, roots)
        if missing and key not in refused:
            said += [f"write the full path of {p}" for p in missing]
            new.append(key)
    if new:
        state.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps((refused + new)[-100:]) + "\n")
    return said
