#!/usr/bin/env python3
"""How a factory agent reports. Writes straight to the office panel, without costing the manager tokens.

  report.py done|blocked|needs-you|idle "result in one line" [--ask "question | why: ... | choice: what follows | ..."]... [--todo "what | why | steps | done when"]... [--note "finding" (start it with "* " to star a key one)]... [--drop "words from a listed item"]... [--reword-of "words of the earlier question"]... [--re <ANSWER or INBOX file>]...

A command the human must run goes in a code span; the panel puts a Copy button beside it (never a "Run in Terminal" choice).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import history  # noqa: E402
import notes  # noqa: E402
import paths  # noqa: E402
import proxy  # noqa: E402
import question as asking  # noqa: E402
import redact  # noqa: E402
import replies  # noqa: E402
import say  # noqa: E402
import todo  # noqa: E402

HC = os.path.expanduser("~/.local/bin/hc")
LUMP = 200  # the longest reply that may be a single line


def one_line(text, limit):
    text = " ".join(redact.clean(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def linked(text, factory):
    """The files a reply names, written in full so the panel can open them; a name that is no file stays as written."""
    def full(match):
        top, _, rest = match[0].partition("/")
        path = (factory if top == "factory" else factory.parent / top) / rest
        return str(path) if path.is_file() else match[0]
    return re.sub(r"(?<![\w/.-])(?:factory|docs|design)/[\w./-]+\.\w+", full, text)


def append(path, line):
    old = path.read_text() if path.exists() else ""
    if line not in old.splitlines():
        with path.open("a") as f:
            f.write(line + "\n")


def incomplete(state, questions):
    """What these questions lack, for the ones not refused before. Remembers them, so sent again they pass."""
    path = state / "refused.json"
    refused = json.loads(path.read_text()) if path.exists() else []
    said, new = [], []
    for text in questions:
        key = hashlib.sha1(text.encode()).hexdigest()
        lacking = asking.missing(text)
        if lacking and key not in refused and not todo.is_task(text) and not todo.listed(state, text):
            said.append(f"{text.split(' | ')[0]!r} lacks {'; '.join(lacking)}")
            new.append(key)
    if new:
        state.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps((refused + new)[-100:]) + "\n")
    return said


def repeated(factory, floor, questions, dropped, reworded):
    """Questions that ask again what is open or answered on this floor (proxy.similar). A match is let through when
    --drop closes it in the same report or --reword-of names it."""
    said = []
    for text in questions:
        for line in proxy.similar(factory, floor, text):
            if not any(proxy.names(w, line) for w in dropped + reworded):
                said.append(f"{text.split(' | ')[0]!r} repeats {line.strip()!r}")
                break
    return said


def clashing(state, todos):
    """To-dos that touch what an open one already does, refused once: sent again unchanged, both stand."""
    path = state / "refused.json"
    refused = json.loads(path.read_text()) if path.exists() else []
    said, new = [], []
    for text in todos:
        key = hashlib.sha1(text.encode()).hexdigest()
        other = todo.clash(state, text)
        if other and key not in refused:
            said.append(f"{text.split(' | ')[0]!r} is about the same branch or request as the open to-do {other.split(' | ')[0]!r}")
            new.append(key)
    if new:
        path.write_text(json.dumps((refused + new)[-100:]) + "\n")
    return said


WORKERS = {"dev", "qa", "ux", "docs", "ba", "res", "sec", "pkg", "infra", "sup"}  # the agent part of the <floor>-<agent> name


def is_worker(agent):
    """A worker's ask or to-do goes to its manager, who decides whether it reaches the human."""
    return agent in WORKERS


def key(text):
    """The match key of an item: its first part, lowercase, punctuation stripped, first 6 words."""
    return " ".join(re.findall(r"\w+", text.split("|")[0].lower())[:6])


def already_asked(factory, floor, agent, items, letthrough):
    """Items whose key matches an open to-do or question of any floor (not the reporter's own: --drop replaces those).
    --drop or --reword-of words naming the open item let it through."""
    said = []
    for file in sorted((factory / "state").glob("*/*.md")) if (factory / "state").is_dir() else []:
        if file.name not in ("todos.md", "questions.md"):
            continue
        for line in file.read_text().splitlines():
            m = re.match(r"- \[ \] ([\w-]+): (.+)$", line)
            if not m or (file.parent.name == floor and m[1] == agent):
                continue
            for text in items:
                if key(text) == key(m[2]) and not any(proxy.names(w, line) for w in letthrough):
                    said.append(f"already asked: {m[2].split(' | ')[0]!r} ({file.parent.name})")
    return said


COLLEAGUE = re.compile(r"\b[\w-]+-(manager|ba|dev|qa|ux|docs|sup|infra|res|sec|pkg)\b")


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("state", choices=["done", "blocked", "needs-you", "idle"])
    args.add_argument("result")
    args.add_argument("--ask", action="append", default=[])
    args.add_argument("--note", action="append", default=[])
    args.add_argument("--todo", action="append", default=[])
    args.add_argument("--drop", action="append", default=[])
    args.add_argument("--reword-of", action="append", default=[], help="words of an earlier question this one really changes the scope of")
    args.add_argument("--re", action="append", default=[], help="the ANSWER or INBOX file this report replies to")
    a = args.parse_args()
    a.result = redact.clean(a.result)
    for field in ("ask", "note", "todo", "drop"):
        setattr(a, field, [redact.clean(x) for x in getattr(a, field)])
    factory = Path(__file__).resolve().parent
    try:
        todos = [todo.template(t, factory) for t in a.todo]
        a.ask = [todo.full_paths(q, factory) for q in a.ask]
    except ValueError as e:
        args.error(str(e))
    if None in todos:
        args.error(f"a to-do needs four parts: {todo.TEMPLATE}")

    if a.re and len(a.result) > LUMP and "\n" not in a.result.strip():
        args.error("nothing was reported. The human reads this reply in the panel: send it as markdown, one line per point "
                   "starting with `- `, and write files as factory/... or docs/... so they open on a click")
    a.result = linked(a.result, factory)

    terminal = os.environ["HC_TERMINAL_ID"]
    got = subprocess.run([HC, "get", terminal, "--json"], capture_output=True, text=True, check=True)
    name = json.loads(got.stdout)["name"]  # <floor>-<agent>
    floor, agent = name.rsplit("-", 1)
    unnamed = replies.remind(factory, floor, agent, a.re)  # before anything is written
    if unnamed:
        listed = "".join(f"\n  {file}: {text}" for file, text in unnamed)
        args.error(f"nothing was reported. No reply is marked on the human's:{listed}\n"
                   "add `--re <file>` if this report replies to it, otherwise run the same command again")
    state = factory / "state" / floor
    state.mkdir(parents=True, exist_ok=True)
    forwarded = []
    if is_worker(agent) and (a.ask or a.todo):
        forwarded = [("ask", q) for q in a.ask] + [("to-do", t) for t in todos]
        a.ask, a.todo, todos = [], [], []
    asked = already_asked(factory, floor, agent, a.ask + todos, [w for w in a.drop + a.reword_of if w.strip()])
    if asked:
        args.error("nothing was reported. " + ". ".join(asked) + ". Carry on without it and wait for the answer; "
                   "if it really differs add --reword-of \"<words of the open one>\", or --drop your own")
    again = repeated(factory, floor, a.ask, [w for w in a.drop if w.strip()], [w for w in a.reword_of if w.strip()])
    if again:
        args.error("nothing was reported. " + ". ".join(again) + ". If it is the same question, act on that answer or wait for the open one. "
                   "If it is a different question, add --reword-of \"<at least two words of the old one>\"; to replace your own open one, --drop it")
    unknown = paths.refused_once(state, a.ask + a.todo + a.note, [factory.parent, Path.cwd()])
    if unknown:
        args.error("nothing was reported. " + "; ".join(unknown) + ". The human cannot open a relative path that is no file here; "
                   "sent again unchanged, it goes through")
    lacking = incomplete(state, a.ask)
    if lacking:
        args.error("nothing was reported. " + ". ".join(lacking) + f". Send it as {asking.EXAMPLE}; "
                   "sent again unchanged, it goes through")
    if a.state == "blocked" and not (a.ask or a.todo or forwarded or any(w.strip() for w in a.drop) or any(COLLEAGUE.search(n) for n in a.note)):
        key = "blocked-" + a.result
        refused = json.loads((state / "refused.json").read_text()) if (state / "refused.json").exists() else []
        if key not in refused:
            (state / "refused.json").write_text(json.dumps((refused + [key])[-100:]) + "\n")
            args.error("nothing was reported. A blocked report must say what unblocks it: add --ask (a decision), --todo (something only "
                       "the human can do), --drop, or a --note naming the colleague who can (<floor>-<role>). "
                       "If you truly have nothing, run the same command again")
    before = (state / "todos.md").read_text() if (state / "todos.md").exists() else None
    for words in a.drop:  # first, so the new wording is not taken for the old
        print(f"dropped {todo.drop(state, agent, words)} listed")
    clashes = clashing(state, todos)
    if clashes:
        if before is not None:
            (state / "todos.md").write_text(before)
        args.error("nothing was reported. " + ". ".join(clashes) + ". The human must never hold two to-dos that disagree: "
                   "replace the old one with --drop \"<words from it>\" in the same report, or send again unchanged if both stand")
    for question in a.ask:
        if todo.is_task(question) and not todo.listed(state, question):
            if before is not None:
                (state / "todos.md").write_text(before)  # put back what was just dropped
            args.error(f"nothing was reported. That is a task, not a question: send it as {todo.TEMPLATE}")

    for kind, text in forwarded:
        say.send(f"{floor}-manager", f"QUESTION {agent} {kind}: {text}"[:1500])
        print(f"sent to {floor}-manager as QUESTION, not the human's list")
    for item in todos:
        print("on the human's to-do list" if todo.add(state, agent, item, update=True) else "already on the to-do list: do not raise it again")
    for question in a.ask:
        if todo.listed(state, question):
            print("not asked: it is on the human's to-do list. Carry on with other work.")
            continue
        append(state / "questions.md", f"- [ ] {agent}: {one_line(question, 1500)}")
    for note in a.note:
        text, star = notes.starred(note)  # a leading "* " marks a key note, shown bold on the notes page (UX-026)
        append(state / "notes.md", f"- {notes.STAR if star else ''}{agent}: {one_line(text, 110)}")
    for sent in replies.reply(factory, floor, a.re, agent, a.result.strip()[:2000]):  # its lines are kept, to read
        print(f"no message of the human's is listed as {sent}: no reply marked")
    result = one_line(a.result, 100)
    if a.state in ("done", "blocked"):
        append(state / "notes.md", f"- {agent} {a.state}: {result}")

    if agent == "manager":  # the human's history: the whole report, with the time
        body = [redact.clean(a.result.strip())] + [f"Finding: {redact.clean(notes.starred(n)[0])}" for n in a.note] + [f"Asks: {redact.clean(q.strip())}" for q in a.ask]
        history.add(floor, agent, a.state, "\n".join(body))

    blocked = "state=blocked" if a.state == "blocked" else "state="
    subprocess.run([HC, "label", terminal, "reported=1", blocked], capture_output=True, check=True)
    if agent != "manager" and a.state in ("done", "blocked"):
        say.send(f"{floor}-manager", f"REPORT {agent} {a.state}: {result}")
    print("reported")
    for line in replies.unanswered(factory, floor, agent):
        print(line)


if __name__ == "__main__":
    main()
