"""on-stop.sh tells the building manager only about a recent message of the human's."""

import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class ManagerStop(unittest.TestCase):
    def told(self, file, age_hours=0, status="new"):
        """Stop the alpha manager, unreported, with one inbox file; True if the building manager was told."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(HERE / "on-stop.sh", root / "on-stop.sh")
            (root / "say.py").write_text(f"open({str(root / 'said')!r}, 'w').write('x')\n")
            hc = root / ".local/bin/hc"
            hc.parent.mkdir(parents=True)
            hc.write_text("#!/bin/sh\necho '{\"name\": \"alpha-manager\", \"labels\": {}}'\n")
            hc.chmod(0o755)
            message = root / "inbox/alpha" / file
            message.parent.mkdir(parents=True)
            message.write_text(f"---\nfloor: alpha\nstatus: {status}\n---\n\nhello\n")
            when = time.time() - age_hours * 3600
            os.utime(message, (when, when))
            env = {**os.environ, "HOME": tmp, "HC_TERMINAL_ID": "t1"}
            subprocess.run(["sh", str(root / "on-stop.sh")], env=env, check=True)
            return (root / "said").exists()

    def test_a_fresh_message_of_the_humans(self):
        self.assertTrue(self.told("2027-01-01T07-00-00.md"))
        self.assertTrue(self.told("2027-01-01T07-00-00-e3e88aec-answer.md"))

    def test_an_agents_message_is_not_the_humans(self):
        self.assertFalse(self.told("2027-01-01T07-00-00-agent-000.md"))

    def test_a_message_older_than_a_day(self):
        self.assertFalse(self.told("2027-01-01T07-00-00.md", age_hours=30))

    def test_a_handled_message(self):
        self.assertFalse(self.told("2027-01-01T07-00-00.md", status="done"))


if __name__ == "__main__":
    unittest.main()
