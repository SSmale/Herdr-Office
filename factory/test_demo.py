import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path

import demo


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Demo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.seen = self.root / "opened"

    def floor(self, body):
        script = self.root / "start.sh"
        script.write_text(body)
        return {"id": "app", "path": str(self.root), "demo": {"url": self.url, "script": "start.sh"}}

    def start(self, floor):
        d = demo.Demo(self.root, floor, opener=("/bin/sh", "-c", f'echo "$0" >> {self.seen}'), wait=20)
        self.addCleanup(d.stop)
        return d, d.start()

    def until(self, d, status):
        for _ in range(200):
            if d.read().get("status") == status:
                return d.read()
            time.sleep(0.1)
        self.fail(f"never {status}: {d.read()}")

    def opened(self, count=0):
        for _ in range(50):
            seen = self.seen.read_text().split() if self.seen.exists() else []
            if len(seen) >= count:
                break
            time.sleep(0.1)
        return seen

    def serving(self):
        return f"echo 'NOTE: sign in as demo'\nexec {sys.executable} -m http.server {self.port} --bind 127.0.0.1\n"

    def test_starts_opens_and_stops(self):
        d, said = self.start(self.floor(self.serving()))
        self.assertIn("Starting", said)
        self.assertEqual(self.until(d, "up")["note"], "sign in as demo")
        self.assertEqual(self.opened(1), [self.url])
        self.assertIn("opened", d.start().lower())  # a second press only opens it
        self.assertEqual(len(self.opened(2)), 2)
        d.stop()
        self.assertEqual(d.read()["status"], "stopped")
        self.assertFalse(demo.listening(self.url))

    def test_a_script_that_dies_is_reported(self):
        d, _ = self.start(self.floor("echo boom; exit 3\n"))
        self.until(d, "failed")
        self.assertEqual(self.opened(), [])
        self.assertIn("boom", d.log.read_text())

    def test_a_port_someone_else_holds_is_left_alone(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", self.port))
            s.listen()
            _, said = self.start(self.floor("exit 0\n"))
        self.assertIn("in use", said)


if __name__ == "__main__":
    unittest.main()
