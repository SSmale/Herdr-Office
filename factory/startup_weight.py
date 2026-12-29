#!/usr/bin/env python3
"""What each role loads at start, heaviest first (FA-178). No model, read only.

`startup_weight.py <floor>` lists, per role, the size of the role sheet, the floor rules text, the project's CLAUDE.md,
the floor's handover file and any file the role sheet says to read first. Tokens are an estimate: characters / 4.
It also writes factory/state/startup.json ({floor: {role: {bytes, tokens}}}) for the Usage screen."""
import json
import re
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
OUT = FACTORY / "state" / "startup.json"
SHEETS = {"ba": "business-analyst", "ux": "ux-designer", "docs": "writer", "sup": "support", "res": "researcher",
          "sec": "security", "mgr": "manager", "manager": "manager", "cm": "community-manager", "cxr": "codex-reviewer",
          "cxs": "codex-security", "cxt": "codex-tester", "pkg": "packager"}
READ_FIRST = re.compile(r"\bread\b[^\n`]*`([^`\s]+\.[a-z]+)`[^\n]*\bfirst\b", re.I)


def sheet(role):
    role = role.lower()
    return SHEETS.get(role) or SHEETS.get(role.rstrip("0123456789")) or role.rstrip("0123456789")


def size(path):
    try:
        return path.stat().st_size
    except OSError:
        return None


def role_weight(factory, repo, role, role_sheet=None, handover=None):
    """{"role", "bytes", "tokens", "files": [{name, bytes, tokens, share}]} heaviest first; a missing file has bytes None."""
    sheet_file = Path(factory) / "roles" / f"{role_sheet or sheet(role)}.md"
    try:
        text = sheet_file.read_text(errors="replace")
    except OSError:
        text = ""
    found = [("roles/_floor-rules.md", Path(factory) / "roles" / "_floor-rules.md"), (f"roles/{sheet_file.name}", sheet_file),
             ("CLAUDE.md", Path(repo) / "CLAUDE.md")]
    found += [(h, Path(repo) / h) for h in ([handover] if handover else [])]
    found += [(m, Path(repo) / m) for m in dict.fromkeys(READ_FIRST.findall(text))]
    files = [{"name": n, "bytes": size(p)} for n, p in found]
    total = sum(f["bytes"] or 0 for f in files)
    for f in files:
        f["tokens"] = None if f["bytes"] is None else f["bytes"] // 4
        f["share"] = None if f["bytes"] is None else (round(100 * f["bytes"] / total) if total else 0)
    files.sort(key=lambda f: (-(f["bytes"] if f["bytes"] is not None else -1), f["name"]))
    return {"role": role, "bytes": total, "tokens": total // 4, "files": files}


def floor_weights(factory, repo, roles, handover):
    rows = [role_weight(factory, repo, r, None, handover) for r in roles]
    return sorted(rows, key=lambda r: (-r["bytes"], r["role"]))


def lines(rows):
    out = []
    for r in rows:
        parts = ", ".join(f"{f['name']} {'absent' if f['bytes'] is None else str(f['bytes']) + 'B ' + str(f['share']) + '%'}" for f in r["files"])
        out.append(f"{r['role']}: {r['bytes']}B, about {r['tokens']} tokens (estimate: chars / 4) = {parts}")
    out.append(f"total: {sum(r['bytes'] for r in rows)}B, about {sum(r['tokens'] for r in rows)} tokens (estimate)")
    return out


def main(argv=None):
    data = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    want = (sys.argv[1:] if argv is None else argv)[:1] and (sys.argv[1:] if argv is None else argv)[0]
    result = {}
    for f in data:
        if (want and f["id"] != want) or not f.get("path") or f.get("machine"):
            continue
        roles = [r.lower() for r in f.get("roles", ["BA", "DEV", "QA", "UX", "DOCS", "SUP", "INFRA", "RES", "SEC"])] + ["manager"]
        rows = floor_weights(FACTORY, Path(f["path"]), roles, f.get("handover"))
        result[f["id"]] = {r["role"]: {"bytes": r["bytes"], "tokens": r["tokens"]} for r in rows}
        if want:
            print("\n".join(lines(rows)))
    old = {}
    try:
        old = json.loads(OUT.read_text())
    except (OSError, ValueError):
        pass
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({**old, **result}) + "\n")


if __name__ == "__main__":
    main()
