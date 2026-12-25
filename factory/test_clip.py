import os, stat, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIP = ROOT / "factory" / "clip.sh"


class ClipTest(unittest.TestCase):
    def run_clip(self, *args):
        d = Path(tempfile.mkdtemp())
        log = d / "args"
        rec = d / "rec.sh"
        rec.write_text('#!/bin/sh\necho "$@" > "%s"\n' % log)
        rec.chmod(rec.stat().st_mode | stat.S_IEXEC)
        env = dict(os.environ, CLIP_RECORDER=str(rec))
        p = subprocess.run(["sh", str(CLIP), *args], capture_output=True, text=True, env=env)
        return p, log

    def test_recorder_gets_duration_and_path(self):
        p, log = self.run_clip("zz-test", "3")
        self.assertEqual(p.returncode, 0, p.stderr)
        out = p.stdout.strip()
        self.assertEqual(out, str(ROOT / "factory/my/clips/zz-test.mov"))
        self.assertEqual(log.read_text().split(), ["-v", "-V", "3", out])

    def test_bad_arguments_refused(self):
        for a in (("x",), ("x", "0"), ("x", "a"), ("../x", "3"), ("", "3")):
            p, _ = self.run_clip(*a)
            self.assertEqual(p.returncode, 2, a)

    def test_clips_are_ignored(self):
        # my/ ignores itself (FA-038): a scratch repo with the folder made the way the factory makes it
        import myfolder
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            myfolder.ensure(Path(d) / "factory" / "my")
            r = subprocess.run(["git", "check-ignore", "factory/my/clips/test.mov"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), "factory/my/clips/test.mov")


if __name__ == "__main__":
    unittest.main()
