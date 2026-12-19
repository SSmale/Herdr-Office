#!/usr/bin/env python3
"""The proxy product owner: a floor's product page and the log of the human's past answers, kept in factory/my/briefs/.

  proxy.py show <floor>                          the page and the last 20 decisions
  proxy.py log <floor> "<question>" "<choice>" "<why>"   appends a decision (the panel does this for each answer)
  proxy.py seed <floor> [--brief <file>]         a draft page and log from the floor's questions and answers; never overwrites
  proxy.py gate "<question>"                     `human` if it touches money, security, privacy or anything hard to undo, else `floor`
  proxy.py similar <floor> "<question>"          open or answered questions and decisions on the same topic; nothing if none
  proxy.py path <floor>                          the page's path, if there is one

Both files are personal (factory/my/ is never committed).
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import redact  # noqa: E402

FACTORY = Path(__file__).resolve().parent
SHOWN = 20  # decisions `show` prints

# What only the human decides. Leans to `human`: a prefix matches, so "deploys" and "deployment" do too.
HUMAN = ("money", "spend", "paid", "pay", "payment", "price", "pricing", "cost", "billing", "invoice", "subscription",
         "secur", "secret", "password", "passphrase", "token", "credential", "private key", "api key",
         "privacy", "personal data", "gdpr", "deploy", "delet", "migrat", "irreversib", "hard to undo",
         "cannot be undone", "force push", "production", "purge", "wipe",
         "drop", "remove", "rename", "truncate", "rewrite", "history", "reset", "email", "address", "user data")
HUMAN_RE = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in HUMAN) + r")", re.I)

# "Same topic": words of 4+ letters, minus these, shared by at least MIN_SHARED and by MIN_RATIO of the longer question.
STOP = frozenset("""about above after again also another any are been before being both can could did does doing each else
ever from further have having here how into just like make many more most much must need next only other over same should
some such than that the their them then there these they this those through under until upon very want what when where which
while who whom whose why will with within would your you our ours""".split())
MIN_SHARED, MIN_RATIO = 3, 0.5


def briefs(factory):
    return factory / "my" / "briefs"


def page(factory, floor):
    return briefs(factory) / f"{floor}.md"


def log_file(factory, floor):
    return briefs(factory) / f"{floor}.decisions.md"


def flat(text):
    return " ".join(redact.clean(str(text)).replace("|", "/").split())


def log(factory, floor, question, choice, why, now=None):
    """One entry: date | question | choice | why. Appended, never edited."""
    path = log_file(factory, floor)
    path.parent.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime(now if now is not None else time.time()))
    entry = f"- {day} | {flat(question)} | {flat(choice)} | {flat(why) or 'none given'}\n"
    old = path.read_text() if path.exists() else "# Decisions\nThe human's answers, newest last. Append only.\n"
    if entry.split(" | ", 1)[1] in (e.split(" | ", 1)[1] for e in old.splitlines(True) if e.startswith("- ") and " | " in e):
        return False  # the same answer, already logged
    path.write_text(old + ("" if old.endswith("\n") else "\n") + entry)
    return True


def entries(factory, floor):
    path = log_file(factory, floor)
    rows = [line[2:].split(" | ") for line in path.read_text().splitlines() if line.startswith("- ")] if path.exists() else []
    return [r for r in rows if len(r) == 4]


def show(factory, floor):
    path = page(factory, floor)
    text = path.read_text().rstrip() if path.exists() else f"No product page for {floor}: run `proxy.py seed {floor}`, then ask the human to edit it."
    last = entries(factory, floor)[-SHOWN:]
    lines = "\n".join(f"- {d}: {q} -> {c} (why: {w})" for d, q, c, w in last) or "none yet"
    return f"{text}\n\n## Decisions (last {SHOWN})\n{lines}"


def gate(text):
    return "human" if HUMAN_RE.search(text) else "floor"


def headline(text):
    """A question without its choices, why and numbering."""
    first = text.split(" | ", 1)[0]
    return re.sub(r"^\s*(?:\(?\d+[.):]|[A-Za-z][.)])\s+", "", first).strip()


def significant(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def words(text):
    return significant(headline(text))


def names(phrase, line):
    """True when the phrase shares at least two whole significant words with the line (--drop, --reword-of)."""
    return len(significant(phrase) & significant(line)) >= 2


def same_topic(a, b):
    x, y = words(a), words(b)
    shared = len(x & y)
    return shared >= MIN_SHARED and shared / max(len(x), len(y)) >= MIN_RATIO


def asked_lines(factory, floor):
    """The floor's questions, open and answered: (line as written, headline)."""
    path = factory / "state" / floor / "questions.md"
    rows = []
    for line in path.read_text().splitlines() if path.exists() else []:
        m = re.match(r"- \[[ x]\] [\w-]+: (.+)$", line)
        if m:
            rows.append((line, m[1]))
    return rows


def similar(factory, floor, question):
    found = [line for line, text in asked_lines(factory, floor) if same_topic(question, text)]
    found += [f"decision {d}: {q} -> {c}" for d, q, c, _ in entries(factory, floor) if same_topic(question, q)]
    return found


SECTIONS = ("Who it is for", "Goal", "v1 scope", "Non-goals", "Principles", "Hard limits")
DEFAULTS = (("Database", r"\bdatabase|postgres|sqlite|mysql"), ("Hosting", r"\bhost(?:ed|ing)?\b|\bvpn\b|reverse proxy"),
            ("Auth", r"\bauth|\blogin|passkey|sign-?in"), ("Language", r"programming language|\bwritten in\b|which language"),
            ("UI library", r"\bui library|\bframework|react|svelte|frontend"), ("Tests", r"\btests?\b|\btesting\b"),
            ("How to reach it", r"away from home|how will you reach|reach the app"))


def answered(factory, floor):
    """(date, question, choice, why) for each answer the human sent, from the floor's inbox, oldest first, one per question."""
    seen, rows = set(), []
    for file in sorted((factory / "inbox" / floor).glob("*-answer.md")) if (factory / "inbox" / floor).is_dir() else []:
        m = re.search(r"Question from [\w-]+: (.+?)\n\nAnswer: (.+)", file.read_text(), re.S)
        if not m:
            continue
        question, choice = m[1].strip(), " ".join(m[2].split())
        key = headline(question).lower()
        if key in seen:
            rows = [r for r in rows if headline(r[1]).lower() != key]  # a later answer to the same question replaces it
        seen.add(key)
        why = next((p.split(":", 1)[1].strip() for p in question.split(" | ") if p.lower().startswith("why:")), "")
        rows.append((file.name[:10], question, choice, why))
    return rows


def seed(factory, floor, brief=None):
    """Writes the draft page and the log. Returns the decisions logged; raises FileExistsError if either file exists."""
    if page(factory, floor).exists() or log_file(factory, floor).exists():
        raise FileExistsError(f"{page(factory, floor).name} or its decisions log exists: edit it, or remove it to seed again")
    rows = answered(factory, floor)
    briefs(factory).mkdir(parents=True, exist_ok=True)
    out = [f"# {floor}: product page (draft)", "A `?` is not known yet: the interview asks about it, or edit this by hand.", ""]
    if brief:
        out += [f"Brief: {brief}", ""]
    for name in SECTIONS:
        out += [f"## {name}", "?", ""]
    out.append("## Defaults for common choices")
    for name, pattern in DEFAULTS:
        hits = [r for r in rows if re.search(pattern, headline(r[1]), re.I)]
        out.append(f"- {name}: " + (f"{hits[-1][2][:80]} (answered {hits[-1][0]})" if hits else "?"))
    page(factory, floor).write_text("\n".join(out) + "\n")
    for date, question, choice, why in rows:
        log(factory, floor, headline(question), choice[:300], why, now=time.mktime(time.strptime(date, "%Y-%m-%d")) + 43200)
    return len(rows)


def main(argv):
    cmd, rest = (argv[:1] or [""])[0], argv[1:]
    if cmd == "show" and len(rest) == 1:
        print(show(FACTORY, rest[0]))
    elif cmd == "log" and len(rest) == 4:
        print("logged" if log(FACTORY, *rest) else "already logged")
    elif cmd == "seed" and rest and (len(rest) == 1 or (len(rest) == 3 and rest[1] == "--brief")):
        try:
            n = seed(FACTORY, rest[0], rest[2] if len(rest) == 3 else None)
        except FileExistsError as e:
            print(e)
            return 1
        print(f"wrote {page(FACTORY, rest[0])} with {n} decisions")
    elif cmd == "gate" and len(rest) == 1:
        print(gate(rest[0]))
    elif cmd == "similar" and len(rest) == 2:
        print("\n".join(similar(FACTORY, *rest)))
    elif cmd == "path" and len(rest) == 1:
        print(page(FACTORY, rest[0]) if page(FACTORY, rest[0]).exists() else "")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
