"""What the human sent (answers and inbox notes) and the reports that name it, for the panel's badges.

One file each, state/<floor>/sent/<name of the inbox file>.json, so a report and the panel never overwrite each
other's items. It goes when the human opens its reply.
"""
import json
from pathlib import Path


def path(factory, floor, name):
    return factory / "state" / floor / "sent" / f"{Path(name).stem}.json"


def save(file, item):
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_suffix(".new")
    new.write_text(json.dumps(item))
    new.replace(file)  # the panel never reads half of one


def sent(factory, floor, name, to, text):
    """The human sent the inbox file `name` to this agent."""
    save(path(factory, floor, name), {"to": to, "text": text, "reply": ""})


def reply(factory, floor, names, agent, said):
    """A report that names these inbox files, by path or file name. Returns the names nothing is listed under."""
    unknown = []
    for name in names:
        file = path(factory, floor, name) if Path(name).stem not in ("", "..") else None
        if file and file.is_file():
            save(file, {**json.loads(file.read_text()), "reply": f"{agent}: {said}"})
        else:
            unknown.append(name)
    return unknown


def listing(factory, floors):
    """Everything sent and not yet read back, newest first."""
    found = [(file.stem, floor, file) for floor in floors for file in (factory / "state" / floor / "sent").glob("*.json")]
    return [{"id": f"{floor}/{stem}", "floor": floor, **json.loads(file.read_text())} for stem, floor, file in sorted(found, reverse=True)]


def seen(factory, item):
    """The human opened this item. It goes once it has a reply; says whether it went."""
    floor, _, stem = item.partition("/")
    found = next((x for x in listing(factory, [floor]) if x["id"] == item), None)
    if not found or not found["reply"]:
        return False
    path(factory, floor, stem).unlink()
    return True
