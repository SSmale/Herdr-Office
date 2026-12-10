#!/usr/bin/env python3
"""The human's to-do list, one per floor: state/<floor>/todos.md. Agents add to it with report.py --todo; the human parks
questions on it. What is on it is not asked again; sending a to-do again replaces its wording.

  - [ ] <from>: <what to do> | <why, and what waits on it> | <steps: 1) … 2) …> | <done when>
"""
import difflib
import re

TEMPLATE = ('--todo "<what you need done> | <why, and what waits on it> | <steps: 1) … 2) …, with full links, full file paths '
            'and any text to paste> | <how the human knows it is done>"')


def template(text, factory=None):
    """The to-do on one line, or None if a part is missing. With factory, its files are written in full."""
    parts = [" ".join(p.split()) for p in text.split("|")]
    if len(parts) < 4 or not all(parts):
        return None
    line = " | ".join(parts)
    return (full_paths(line, factory) if factory else line)[:1500]


def full_paths(text, factory):
    """Files under factory written in full, so the human can open them; ValueError if one is not there."""
    def full(match):
        path = factory / match[1]
        if not path.is_file():
            raise ValueError(f"no such file: {path}")
        return str(path)
    return re.sub(rf"(?:{re.escape(str(factory))}/|(?<![\w/])factory/)([\w./-]+\.\w+)", full, text)


def is_task(question):
    """Something for the human to do rather than decide: it opens with the doing, or asks only whether it is done."""
    asked, *choices = [p.strip() for p in question.split("|")]
    choices = [c.split(": ")[0] for c in choices]
    opening = r"(task for you|please |set up |log ?in |sign in |install |run |open (a|an|and|the) |create (a|an|the) )"
    return bool(re.match(opening, asked, re.I)) or {"done", "not yet"} <= {c.lower() for c in choices}


def from_question(asker, question, choices, why=""):
    """A parked question as a to-do in the same four parts."""
    pick = f"Choose one of: {' / '.join(choices)}" if choices else "Decide your answer"
    why = f"{why.rstrip('.')}. " if why else ""
    return (f"{question} | {why}{asker} asked this and has no answer yet | 1) {pick}. 2) Press Message and send your answer. "
            f"3) Press Done. | {asker} has your answer")

def head(text):
    """What is asked, without the detail after it, in plain words."""
    return " ".join(re.findall(r"\w+", text.split("|")[0].lower()))


def listed(state, text):
    """The open to-do that already covers this, or None. Close wording of the first part counts."""
    path = state / "todos.md"
    for line in path.read_text().splitlines() if path.exists() else []:
        match = re.match(r"- \[ \] [\w-]+: (.+)$", line)
        if match and re.findall(r"\d+", head(match[1])) == re.findall(r"\d+", head(text)) and difflib.SequenceMatcher(None, head(match[1]), head(text), autojunk=False).ratio() >= 0.8:
            return match[1]
    return None


def refs(text):
    """The branches and merge requests, pull requests or issues a to-do names."""
    numbers = re.findall(r"(?<![\w&])[#!](\d+)\b|/(?:pull|issues|merge_requests)/(\d+)", text)
    branches = re.findall(r"\b(?:feat|fix|docs|chore|ci|test|refactor|build|perf)/[\w./-]*\w", text)
    return {a or b for a, b in numbers} | set(branches)


def clash(state, text):
    """An open to-do, other than the one this rewords, that names the same branch or request; None if there is none."""
    path = state / "todos.md"
    same = listed(state, text)
    for line in path.read_text().splitlines() if path.exists() else []:
        match = re.match(r"- \[ \] [\w-]+: (.+)$", line)
        if match and match[1] != same and refs(match[1]) & refs(text):
            return match[1]
    return None


def drop(state, agent, words):
    """Closes the agent's own open questions and to-dos that contain these words, to be sent again reworded or as one.
    The manager may close anyone's on its floor. Returns how many."""
    words, count = " ".join(words.split()).lower(), 0
    for name in ("questions.md", "todos.md"):
        path = state / name
        if not words or not path.exists():
            continue
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            match = re.match(r"- \[ \] ([\w-]+): (.+)$", line)
            if match and (agent == "manager" or match[1] == agent) and words in match[2].lower():
                lines[i] = line.replace("- [ ]", "- [x]", 1)
                count += 1
        path.write_text("".join(f"{line}\n" for line in lines))
    return count


def add(state, agent, text, update=False):
    """False when it is there already; with update, new wording replaces the old."""
    path = state / "todos.md"
    old = listed(state, text)
    if old:
        if not update or old == text:
            return False
        path.write_text("".join(f"{line.split(': ', 1)[0]}: {text}\n" if line.startswith("- [ ] ") and line.endswith(f": {old}")
                                else f"{line}\n" for line in path.read_text().splitlines()))
        return True
    state.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(f"- [ ] {agent}: {text}\n")
    return True
