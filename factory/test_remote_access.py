"""FA-074: a feature reads a floor's files through the access layer (the floor's `via`, or the state mirror), never directly.

The panel may read the factory's own files (`<root>/factory/...`, VERSION) and the mirror under `factory/state/` that the
timer fills from every floor, local or remote. Any other `readTextFile` is a read of a floor's own files that a floor on
another machine cannot answer. A new one fails here: route it through `run(via, ...)` in `status.js`, or, if the file is
the factory's own or mirrored, add its argument to ALLOWED with the reason."""
import re
import unittest
from collections import Counter
from pathlib import Path

MOD = Path(__file__).parent / "mods" / "factory"
# argument of readTextFile -> why it is not a floor's own file
ALLOWED = {
    "`${this.root}/VERSION`": "the factory's own",
    "`${this.root}/factory/role_names.json`": "the factory's own",
    "`${this.root}/factory/my/floors.json`": "the floor list itself",
    "`${this.root}/factory/my/budget.json`": "the factory's own settings (desks.shuffle)",
    "`${this.root}/factory/state/drafts.json`": "mirror/state",
    "`${this.root}/factory/state/seen.json`": "mirror/state",
    "`${this.root}/factory/state/update.json`": "mirror/state",
    "`${this.root}/factory/state/docs-${at}.json`": "mirror of a floor's docs",
    "`${this.root}/factory/state/tickets-${id}.json`": "mirror of a floor's tickets",
    "`${root}/factory/state/tokens.json`": "mirror/state",
    "`${root}/factory/state/startup.json`": "mirror/state",
    "`${root}/factory/state/${f.id}/live.json`": "mirror/state (remote.py live)",
    "`${root}/factory/state/board.json`": "mirror/state",
    "`${root}/factory/state/ci.json`": "mirror/state",
    "`${root}/factory/state/demo/${f.id}.json`": "mirror/state",
    "`${root}/factory/state/remote/${f.id}.json`": "mirror of a remote floor",
    "`${root}/factory/state/limits.json`": "mirror/state",
    "`${root}/factory/my/budget.json`": "the factory's own",
    "`${root}/factory/state/machine.json`": "mirror/state",
    "`${root}/factory/state/allocation.json`": "mirror/state",
    "`${dir}/${file}`": "factory/state/<floor>/ findings the timer mirrors",
    # paths the panel was given by a listing of the mirror or by the human opening a file (not a floor's working tree)
    "t.file": "a file of the ticket list the mirror names",
    "file": "a file the mirror's listing names",
    "path": "a file the human opened, or the reload marker",
}


class RemoteAccess(unittest.TestCase):
    def test_no_feature_reads_a_floors_files_directly(self):
        found = Counter()
        for js in ("main.js", "status.js"):
            for arg in re.findall(r"readTextFile\(([^()]*(?:\([^()]*\)[^()]*)*)\)", (MOD / js).read_text()):
                found[arg.strip()] += 1
        new = sorted(a for a in found if a not in ALLOWED)
        self.assertEqual(new, [], "a direct read of a floor's files: go through the floor's via (status.js run), "
                         "or list it in ALLOWED with the reason it is the factory's own or mirrored: " + ", ".join(new))

    def test_the_allow_list_has_no_dead_entries(self):
        text = "".join((MOD / js).read_text() for js in ("main.js", "status.js"))
        self.assertEqual([a for a in ALLOWED if f"readTextFile({a}" not in text], [])


if __name__ == "__main__":
    unittest.main()
