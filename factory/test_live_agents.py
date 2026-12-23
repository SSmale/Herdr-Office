"""The panel reads a machine floor's agents through its `via` (floorTerminals in factory/mods/factory/text.js)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE = Path(__file__).parent / "mods" / "factory" / "text.js"

# a host hc that knows no machines, and a node behind ["ssh", "hub"] that lists its own terminals
STUBS = """
const calls = [];
const node = [{ name: "alpha-manager", address: "node1/t1" }, { name: "alpha-dev", address: "node1/t2" }, { name: "beta-dev", address: "node1/t3" }];
const host = [{ name: "beta-dev", address: "t9" }];
const ask = async (via, args) => {
  calls.push([...via, ...args]);
  const list = via.length ? node : host;
  return args[0] === "ls" ? { terminals: list } : list.find((t) => t.address === args[1]);
};
"""


def live(floor):
    script = SOURCE.read_text().replace("export ", "") + STUBS + f"\nfloorTerminals({json.dumps(floor)}, ask).then((r) => console.log(JSON.stringify({{ names: r.map((x) => x.terminal.name), calls }})));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class MachineFloor(unittest.TestCase):
    def test_a_machine_floor_is_read_through_its_via(self):
        got = live({"id": "alpha", "machine": "node1", "via": ["ssh", "hub"]})
        self.assertEqual(got["names"], ["alpha-manager", "alpha-dev"])
        self.assertTrue(all(c[:2] == ["ssh", "hub"] for c in got["calls"]), got["calls"])  # nothing asked of the host hc

    def test_only_the_floors_own_machine_counts(self):
        self.assertEqual(live({"id": "beta", "machine": "node2", "via": ["ssh", "hub"]})["names"], [])
        self.assertEqual(live({"id": "beta", "machine": "node1", "via": ["ssh", "hub"]})["names"], ["beta-dev"])

    def test_a_local_floor_still_uses_the_host_hc(self):
        got = live({"id": "beta"})
        self.assertEqual(got["names"], ["beta-dev"])
        self.assertTrue(all(c[0] in ("ls", "get") for c in got["calls"]))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class MachineSeatRole(unittest.TestCase):
    def role(self, terminal, floor="alpha"):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(agentRole({json.dumps(terminal)}, {json.dumps(floor)})));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-500:]
        return json.loads(out.stdout)

    def test_a_seat_with_no_labels_gets_its_role_from_its_name(self):
        self.assertEqual(self.role({"name": "alpha-manager", "address": "node1/t1"}), "MGR")
        self.assertEqual(self.role({"name": "alpha-dev2"}), "DEV")

    def test_a_labelled_role_wins_and_a_nameless_seat_still_has_a_role(self):
        self.assertEqual(self.role({"name": "alpha-x", "labels": {"role": "QA"}}), "QA")
        self.assertEqual(self.role({"address": "node1/t4"}), "AGENT")
