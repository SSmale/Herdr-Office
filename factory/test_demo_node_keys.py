"""FA-187: a demo node holds public keys only, and reaches no user's desktop, web view or key."""
import re, stat, subprocess, tempfile, unittest
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent / "demo/nodes-demo"
COMPOSE = (DEMO / "docker-compose.yml").read_text()
ENTRY = (DEMO / "docker/user/entrypoint.sh").read_text()


def service(name):
    return re.search(rf"\n  {name}:(.*?)(?=\n  [\w-]+:|\nvolumes:)", COMPOSE, re.S).group(1)


class NodeKeys(unittest.TestCase):
    def test_nodes_never_mount_a_private_key(self):
        mine = [service(f"node{n}") for n in (1, 2, 3)]
        anchor = COMPOSE.split("x-node:")[1].split("x-user:")[0]
        for text in [anchor, *mine]:
            self.assertNotIn("userkey", text)
            self.assertIn("pubkeys:/keys:ro", text)

    def test_each_user_mounts_only_its_own_private_key(self):
        anchor = COMPOSE.split("x-user:")[1].split("\nservices:")[0]
        self.assertNotIn("volumes:", anchor)
        for n in (1, 2, 3):
            self.assertEqual(re.findall(r"[\w-]*keys?\d*:/[\w/]+", service(f"user{n}")), [f"userkey{n}:/keys"])

    def test_keygen_publishes_only_public_keys(self):
        script = re.search(r'sh -c "(.*?)"$', service("keygen"), re.S).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            dirs = {k: Path(tmp, k) for k in ("pubkeys", "userkey1", "userkey2", "userkey3")}
            for d in dirs.values():
                d.mkdir()
            script = script.split("&&", 1)[1].replace("$$", "$")
            script = script.replace("/userkey", f"{tmp}/userkey").replace("/pubkeys", str(dirs["pubkeys"]))
            subprocess.run(["sh", "-c", script], check=True)
            self.assertEqual(sorted(p.name for p in dirs["pubkeys"].iterdir()), ["user1.pub", "user2.pub", "user3.pub"])
            for n in (1, 2, 3):
                private = dirs[f"userkey{n}"] / f"user{n}"
                self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o600)
                self.assertEqual(sorted(p.name for p in dirs[f"userkey{n}"].iterdir()), [f"user{n}", f"user{n}.pub", "vnc"])
                password = dirs[f"userkey{n}"] / "vnc"
                self.assertEqual(len(password.read_text().strip()), 8)
                self.assertEqual(stat.S_IMODE(password.stat().st_mode), 0o600)


class UserPorts(unittest.TestCase):
    def test_nodes_are_on_no_desk_network(self):
        for n in (1, 2, 3):
            self.assertNotIn("desk", service(f"node{n}"))

    def test_each_user_has_its_own_desk_network(self):
        for n in (1, 2):
            self.assertIn(f"networks: {{default: {{}}, desk{n}: {{aliases: [desk]}}}}", service(f"user{n}"))

    def test_host_ports_are_published_from_the_desk_network_only(self):
        for n in (1, 2):
            self.assertNotIn("ports:", service(f"user{n}"))
            door = service(f"door{n}")
            self.assertIn(f"networks: [desk{n}]\n", door)
            self.assertIn(f'ports: ["127.0.0.1:${{DEMO_VNC_{n}:-608{n}}}:6080", "127.0.0.1:${{DEMO_PORT_{n}:-808{n}}}:8080"]', door)

    def test_vnc_listens_on_loopback_only(self):
        self.assertRegex(ENTRY, r"x11vnc .*-localhost")

    def test_vnc_needs_a_password(self):
        self.assertRegex(ENTRY, r"x11vnc .*-passwdfile /keys/vnc ")
        self.assertNotIn("-nopw", ENTRY)

    def test_web_ports_listen_on_the_desk_address_only(self):
        self.assertIn("DESK=$(getent ahostsv4 desk", ENTRY)
        self.assertIn('[ -n "$DESK" ]', ENTRY)
        self.assertIn('websockify --web /usr/share/novnc "$DESK:6080" localhost:5900', ENTRY)
        self.assertIn('nodesweb "$DESK:8080"', ENTRY)


if __name__ == "__main__":
    unittest.main()
