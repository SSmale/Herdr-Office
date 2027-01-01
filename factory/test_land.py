import pathlib, sys, types, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
try:
    import public  # noqa: F401  (test_public needs the real one, so never shadow it)
except ImportError:  # it is personal, so the public copy has none
    sys.modules['public'] = types.SimpleNamespace(PUBLIC=pathlib.Path('.'), REPO=pathlib.Path('.'))
import land


class DocsOnly(unittest.TestCase):
    def landed(self, pending):
        calls = []

        def run(cmd, cwd):
            calls.append(" ".join(map(str, cmd)))
            return "\n".join(pending) if "diff" in cmd else ""

        with mock.patch.object(land, "run", run), mock.patch.object(land, "ask_reload", lambda: ""), \
                mock.patch.object(pathlib.Path, "read_text", lambda self: "1.0.0"), mock.patch("builtins.print"):
            land.main()
        self.assertTrue(any("merge --ff-only" in c for c in calls), "the checkout is still updated")
        return any("public.py pull" in c for c in calls)

    def test_docs_and_release_files_only_are_not_landed(self):
        self.assertFalse(self.landed(["docs/tickets/FA-1.md", "docs/roadmap.md", "VERSION", "CHANGELOG.md"]))

    def test_nothing_new_is_not_landed(self):
        self.assertFalse(self.landed([]))

    def test_code_is_landed(self):
        self.assertTrue(self.landed(["docs/roadmap.md", "factory/guard.py"]))

    def test_a_markdown_file_outside_docs_is_landed(self):
        self.assertTrue(self.landed(["factory/roles/dev.md"]))


if __name__ == "__main__":
    unittest.main()
