"""FA-187: a demo node holds public keys only."""
import re, stat, subprocess, tempfile, unittest
from pathlib import Path

COMPOSE = (Path(__file__).resolve().parent.parent / "demo/nodes-demo/docker-compose.yml").read_text()


class NodeKeys(unittest.TestCase):
    def test_nodes_never_mount_the_private_keys(self):
        mine = [l for l in COMPOSE.splitlines() if re.match(r"  node\d:", l)]
        anchor = COMPOSE.split("x-node:")[1].split("x-user:")[0]
        self.assertEqual(len(mine), 3)
        for text in [anchor, *mine]:
            self.assertEqual(re.findall(r"(?<![\w-])keys:/", text), [])
            self.assertIn("pubkeys:/keys:ro", text)

    def test_keygen_publishes_only_public_keys(self):
        script = re.search(r'keygen:.*?sh -c "(.*?)"\n', COMPOSE, re.S).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            private, public = Path(tmp, "private"), Path(tmp, "public")
            private.mkdir()
            public.mkdir()
            script = script.split("&&", 1)[1].replace("$$", "$").replace("/pubkeys", str(public)).replace("/keys", str(private))
            subprocess.run(["sh", "-c", script], check=True)
            self.assertEqual(sorted(p.name for p in public.iterdir()), ["user1.pub", "user2.pub", "user3.pub"])
            for name in ("user1", "user2", "user3"):
                self.assertEqual(stat.S_IMODE((private / name).stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
