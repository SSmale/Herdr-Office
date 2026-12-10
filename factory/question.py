"""A question to the human, written on one line:

  Which login? | why: operators wait on it | Email link (recommended): nothing to remember | Password: works offline

One "why:" part; each choice as "label: consequence"; at most one marked "(recommended)"; "pick: any" when more than
one choice may be ticked (otherwise one). The panel reads the same line (mods/factory/main.js).
"""
import re

RECOMMENDED = re.compile(r"\s*\(recommended\)", re.I)

EXAMPLE = '--ask "<question> | why: <why it matters> | <choice> (recommended): <what follows> | <choice>: <what follows>"'


def parse(text):
    asked, *parts = [p.strip() for p in text.split(" | ")]
    found = {"question": asked, "why": "", "choices": [], "any": False}
    for part in parts:
        key, _, value = part.partition(":")
        if key.strip().lower() == "why":
            found["why"] = value.strip()
        elif key.strip().lower() == "pick" and value.strip().lower() in ("one", "any"):
            found["any"] = value.strip().lower() == "any"
        else:
            label, _, consequence = RECOMMENDED.sub("", part).partition(": ")
            found["choices"].append({"label": label.strip(), "consequence": consequence.strip(),
                                     "recommended": bool(RECOMMENDED.search(part))})
    return found


def missing(text):
    """What a question lacks to be decided from, one line each."""
    q = parse(text)
    lacking = [] if q["why"] else ['a "why: ..." part saying why it matters']
    return lacking + [f'what follows from "{c["label"]}" (write it "{c["label"]}: ...")' for c in q["choices"] if not c["consequence"]]
