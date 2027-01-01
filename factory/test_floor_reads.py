"""FA-100: a Python script reads a floor's files through the access layer, never straight from the floor's checkout.

The access layer is `board.root_of` (the floor's checkout, or the copy `remote.py state` keeps of a node floor's files),
and, for anything that must run on the node, `remote.py` / `desk.py` / `chat.py` / `consolidate.py` through `hc exec --on`.
A script that names a floor's `path` or `checkout` itself is a read a floor on another machine cannot answer. A new one
fails here with its file and line: use the layer, or add the file to ALLOWED with the reason it is safe, and its count.
The panel's JavaScript is scanned by test_remote_access.py."""
import re
import tempfile
import unittest
from pathlib import Path

FACTORY = Path(__file__).parent
DIRECT = re.compile(r"""\[\s*["'](?:path|checkout)["']\s*\]|\.get\(\s*["'](?:path|checkout)["']""")
# file -> (lines that may match, why they are safe)
ALLOWED = {
    "board.py": (2, "the access layer: root_of picks the checkout or the node floor's mirror"),
    "remote.py": (12, "the access layer: runs on the node through hc exec --on, and writes the mirror; node_ticket_path names the node checkout of a ticket the node edits"),
    "desk.py": (1, "the access layer: names the node's factory folder for hc exec --on"),
    "chat.py": (2, "the access layer: names the node's factory folder for hc exec --on"),
    "nodefiles.py": (2, "the node's own checkout path, written into the floor list made on that node; reads no floor file"),
    "consolidate.py": (3, "runs on the node through hc exec --on"),
    "audit.py": (2, "builds a transcript folder name from the path; reads no floor file"),
    "tokens.py": (2, "builds a transcript folder name from the path; reads no floor file"),
    "startup_weight.py": (2, "sizes of a local floor's CLAUDE.md and handover; a node floor has no path and is skipped"),
    "checkouts.py": (2, "local git of a floor that has a path; a node floor has none and is skipped"),
    "ci.py": (2, "asks a local checkout's forge; a node floor has no path and is skipped"),
    "health.py": (6, "local git of a floor that has a path; a node floor has none and is skipped"),
    "demo.py": (1, "starts the floor's demo script in a local checkout only"),
    "doccheck.py": (2, "checks a local checkout's docs; a node floor has no path and is skipped"),
    "guard.py": (3, "a pull request's changed file path, not a floor path; and the local-merge floor's own checkout (a local floor has no node)"),
    "gazette.py": (2, "a local checkout's history and ready tickets; a node floor has no path and is skipped"),
    "gitea_review.py": (2, "a changed file's path in a pull request, not a floor path"),
}


def scan(folder):
    """{file name: [(line number, text)]} of the direct uses of a floor's path in the scripts of the folder."""
    found = {}
    for script in sorted(folder.glob("*.py")):
        if script.name.startswith("test_"):
            continue
        hits = [(n, line.strip()) for n, line in enumerate(script.read_text().splitlines(), 1) if DIRECT.search(line)]
        if hits:
            found[script.name] = hits
    return found


def new_ones(found):
    return [f"{name}:{n}: {text}" for name, hits in found.items() for n, text in hits[ALLOWED.get(name, (0,))[0]:]]


class FloorReads(unittest.TestCase):
    def test_no_script_reads_a_floors_checkout_directly(self):
        new = new_ones(scan(FACTORY))
        self.assertEqual(new, [], "a direct use of a floor's path: go through board.root_of or hc exec --on (docs/remote-nodes.md), "
                         "or allow the file in ALLOWED with the reason it is safe")

    def test_the_allow_list_is_exact_and_has_reasons(self):
        found = scan(FACTORY)
        for name, (count, why) in ALLOWED.items():
            self.assertTrue(why.strip(), name)
            self.assertEqual(len(found.get(name, [])), count, f"{name}: update the count in ALLOWED")

    def test_a_new_direct_read_fails_with_file_and_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "newfeature.py").write_text('def f(floor):\n    return open(floor["path"] + "/x").read()\n')
            (folder / "board.py").write_text('\n'.join(['x = floor["path"]'] * (ALLOWED["board.py"][0] + 1)))
            new = new_ones(scan(folder))
        self.assertEqual(len(new), 2)
        self.assertTrue(any(n.startswith("newfeature.py:2:") for n in new))
        self.assertTrue(any(n.startswith(f"board.py:{ALLOWED['board.py'][0] + 1}:") for n in new))


if __name__ == "__main__":
    unittest.main()
