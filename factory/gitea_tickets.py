"""A Gitea floor keeps its tickets as issues. This turns a ticket file into an issue and back, so the Board and the
ticket views read an issue as they read a file, and the dev agent can be handed only what is assigned to it.

An issue: title `<id>: <title>`, labels `status/<word>` and `priority/<n>` (they win over the body), and a body that is
the ticket's own text (front matter and sections), so it round-trips. An issue that is not a ticket file shows as
`I-<index>`. Standard library only; no tokens."""
import json
import re

HEAD = re.compile(r"---\n(.*?)\n---\n?", re.S)
FIELDS = ("status", "priority")


def names(value):
    """Label or assignee names from what `tea ... --output json` gives: a list of names or objects, or one comma text."""
    if not value:
        return []
    items = value.split(",") if isinstance(value, str) else value
    out = [(i.get("name") or i.get("login") or i.get("username") or "") if isinstance(i, dict) else str(i) for i in items]
    return [n.strip() for n in out if n.strip()]


def fields_of(text):
    """(front matter lines in order, the text after it)."""
    m = HEAD.match(text)
    if not m:
        return [], text
    return m.group(1).split("\n"), text[m.end():]


def value(lines, key):
    for line in lines:
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip()
    return ""


def to_issue(text):
    """{title, body, labels} to create an issue from a ticket file's text."""
    lines, _ = fields_of(text)
    labels = [f"{k}/{v}" for k in FIELDS if (v := value(lines, k))]
    return {"title": f"{value(lines, 'id')}: {value(lines, 'title')}", "body": text, "labels": labels}


def from_issue(issue):
    """The ticket file's text for an issue, its labels and open or closed state applied over the body."""
    labels = names(issue.get("labels"))
    state = {k: l.split("/", 1)[1] for l in labels for k in FIELDS if l.startswith(f"{k}/")}
    if issue.get("state") == "closed":
        state["status"] = "done"
    lines, rest = fields_of(issue.get("body") or "")
    if not value(lines, "id"):
        title = issue.get("title", "")
        lines = [f"id: I-{issue.get('index') or issue.get('number')}", f"title: {title}", "status: todo"]
        rest = (issue.get("body") or "").rstrip("\n") + "\n"
    for key, val in state.items():
        if any(l.startswith(f"{key}:") for l in lines):
            lines = [f"{key}: {val}" if l.startswith(f"{key}:") else l for l in lines]
        else:
            lines.append(f"{key}: {val}")
    return "---\n" + "\n".join(lines) + "\n---\n" + rest


def assigned(issues, user):
    """The open issues assigned to `user`: the only work that agent picks up."""
    return [i for i in issues if i.get("state") != "closed" and user in names(i.get("assignees"))]


def tickets_from(out):
    """[(file name, ticket text)] from the JSON of `tea issues list`; nothing for anything else."""
    try:
        issues = json.loads(out) if out else []
    except ValueError:
        return []
    found = []
    for issue in issues if isinstance(issues, list) else []:
        if not isinstance(issue, dict):
            continue
        text = from_issue(issue)
        name = value(fields_of(text)[0], "id")
        if re.fullmatch(r"[\w.-]+", name):
            found.append((f"{name}.md", text))
    return found
