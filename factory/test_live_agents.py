"""The panel reads a machine floor's agents through its `via` (floorTerminals in factory/mods/factory/text.js)."""
import json
import shutil
import subprocess
import unittest

import nodever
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


@unittest.skipUnless(nodever.usable(), nodever.REASON)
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


PEEK = SOURCE.read_text().replace("export ", "")


def peek(address, floors):  # the argv without the PATH wrapper, which has its own test
    script = PEEK + f"\nconsole.log(JSON.stringify(peekAction({json.dumps(address)}, {json.dumps(floors)})));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    action = json.loads(out.stdout)
    if action[0] == "terminal.open":
        argv = action[1]["argv"]
        assert argv[:2] == ["sh", "-c"] and argv[3] == "sh" and "/usr/local/bin" in argv[2] and argv[2].endswith('"$@"; hc kill "$HC_TERMINAL_ID"') and 'hc label "$HC_TERMINAL_ID" "attach=' in argv[2], argv
        action[1]["argv"] = argv[4:]
    return action


def action_for(address, floors, shells):
    script = PEEK + f"\nconsole.log(JSON.stringify(terminalAction({json.dumps(address)}, {json.dumps(floors)}, {json.dumps(shells)})));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    return json.loads(out.stdout)


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class NoLeakedShells(unittest.TestCase):  # FA-107
    floors = [{"id": "alpha", "machine": "node1", "via": ["ssh", "hub"]}]

    def test_an_open_attach_shell_is_peeked_not_opened_again(self):
        got = action_for("node1/t2", self.floors, [{"address": "t77"}])
        self.assertEqual(got, ["terminal.peek", {"terminal": "t77"}])

    def test_the_first_press_opens_one_labelled_self_ending_tab(self):
        got = action_for("node1/t2", self.floors, [])
        self.assertEqual(got[0], "terminal.open")
        script = got[1]["argv"][2]
        self.assertIn('attach=node1/t2', script)  # the label a second press finds it by
        self.assertTrue(script.endswith('hc kill "$HC_TERMINAL_ID"'))  # the shell the host leaves behind ends too

    def test_a_remote_press_never_opens_a_tab_without_a_way_to_find_it(self):
        for shells in ([], [{"address": "t1"}]):
            got = action_for("node1/t2", self.floors, shells)
            if got[0] == "terminal.open":
                self.assertIn("attach=", got[1]["argv"][2])


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class Peek(unittest.TestCase):
    floors = [{"id": "alpha", "machine": "node1", "via": ["ssh", "hub"]}, {"id": "beta"}]

    def test_a_local_terminal_is_peeked_by_the_panel(self):
        self.assertEqual(peek("t7", self.floors), ["terminal.peek", {"terminal": "t7"}])

    def test_a_machine_terminal_opens_through_its_floors_via(self):
        self.assertEqual(peek("node1/t2", self.floors), ["terminal.open", {"argv": ["ssh", "-t", "hub", "hc", "attach", "node1/t2"], "place": "tab"}])

    def test_a_docker_via_gets_a_terminal_for_the_attach(self):
        floors = [{"id": "a", "machine": "n2", "via": ["docker", "exec", "nodes-demo-user1-1"]}]
        self.assertEqual(peek("n2/t2", floors)[1]["argv"], ["docker", "exec", "-it", "nodes-demo-user1-1", "hc", "attach", "n2/t2"])

    def test_an_ssh_via_gets_a_terminal_for_the_attach(self):
        floors = [{"id": "a", "machine": "n2", "via": ["ssh", "hub"]}]
        self.assertEqual(peek("n2/t2", floors)[1]["argv"], ["ssh", "-t", "hub", "hc", "attach", "n2/t2"])

    def test_a_via_that_has_a_terminal_already_is_left_alone(self):
        floors = [{"id": "a", "machine": "n2", "via": ["docker", "exec", "-it", "c"]}]
        self.assertEqual(peek("n2/t2", floors)[1]["argv"], ["docker", "exec", "-it", "c", "hc", "attach", "n2/t2"])

    def test_the_peek_action_command_shows_the_argv(self):
        self.assertIn("peek-action", (SOURCE.parent / "main.js").read_text())

    def test_a_machine_without_a_via_is_left_to_the_panel(self):
        self.assertEqual(peek("node9/t2", self.floors), ["terminal.peek", {"terminal": "node9/t2"}])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class MachineSeatRole(unittest.TestCase):
    def role(self, terminal, floor="alpha"):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(agentRole({json.dumps(terminal)}, {json.dumps(floor)})));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-500:]
        return json.loads(out.stdout)

    def test_a_seat_with_no_labels_gets_its_role_from_its_name(self):
        self.assertEqual(self.role({"name": "alpha-manager", "address": "node1/t1"}), "MGR")
        self.assertEqual(self.role({"name": "alpha-dev2"}), "DEV")

    def test_a_role_labelled_in_lower_case_or_as_manager_still_finds_its_desk(self):  # UX-148
        self.assertEqual(self.role({"name": "alpha-manager", "labels": {"role": "manager"}}), "MGR")
        self.assertEqual(self.role({"name": "alpha-dev", "labels": {"role": "dev"}}), "DEV")

    def test_a_labelled_role_wins_and_a_nameless_seat_still_has_a_role(self):
        self.assertEqual(self.role({"name": "alpha-x", "labels": {"role": "QA"}}), "QA")
        self.assertEqual(self.role({"address": "node1/t4"}), "AGENT")


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class EveryAgentSeated(unittest.TestCase):
    def roles(self, listed, agents, floor="alpha"):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(seatRoles({json.dumps(listed)}, {json.dumps(agents)}, {json.dumps(floor)})));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-500:]
        return json.loads(out.stdout)

    def test_an_agent_the_floor_lists_no_desk_for_gets_one(self):
        agents = [{"name": f"alpha-{n}", "role": r} for n, r in [("manager", "MGR"), ("ba", "BA"), ("dev", "DEV"), ("qa", "QA")]]
        self.assertEqual(self.roles(["MGR", "BA"], agents), ["MGR", "BA", "DEV", "QA"])

    def test_listed_desks_are_kept_and_not_doubled(self):
        agents = [{"name": "alpha-dev", "role": "DEV"}, {"name": "alpha-dev2", "role": "DEV"}]
        self.assertEqual(self.roles(["MGR", "DEV", "DEV2"], agents), ["MGR", "DEV", "DEV2"])

    def test_every_agent_of_a_remote_floor_has_one_desk(self):  # UX-148: alpha, beta, gamma run manager, dev, qa
        for label in ({"manager": "MGR", "dev": "DEV", "qa": "QA"}, {"manager": "manager", "dev": "dev", "qa": "qa"}):
            agents = [{"name": f"alpha-{n}", "role": r} for n, r in label.items()]
            agents = [{**a, "role": {"MANAGER": "MGR"}.get(a["role"].upper(), a["role"].upper())} for a in agents]
            self.assertEqual(self.roles(["MGR", "DEV", "QA"], agents), ["MGR", "DEV", "QA"])

    def test_an_unlisted_numbered_agent_keeps_its_number(self):
        self.assertEqual(self.roles(["MGR"], [{"name": "alpha-qa2", "role": "QA"}]), ["MGR", "QA2"])


PROBLEM = SOURCE.read_text().replace("export ", "")


def problem(address, floors, live):
    script = PROBLEM + f"\nconsole.log(JSON.stringify(peekProblem({json.dumps(address)}, {json.dumps(floors)}, {json.dumps(live)})));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    return json.loads(out.stdout)


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class PeekFailsAloud(unittest.TestCase):
    """FA-097: the panel's `run` gives no answer, so a Terminal press that opens nothing looked like a dead button."""
    floors = [{"id": "alpha", "machine": "node1", "via": ["ssh", "hub"]}]

    def test_a_running_local_terminal_has_no_problem(self):
        self.assertEqual(problem("t7", self.floors, ["t7", "t8"]), "")

    def test_a_local_terminal_that_is_gone_says_so(self):
        self.assertIn("t7", problem("t7", self.floors, ["t8"]))

    def test_a_machine_through_a_via_is_not_checked_here(self):
        self.assertEqual(problem("node1/t2", self.floors, []), "")

    def test_a_machine_with_no_via_says_why(self):
        self.assertIn("via", problem("node9/t2", self.floors, ["t7"]))

    def test_the_press_command_and_the_check_are_wired(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("peekProblem(", main)
        self.assertIn("cmd.pressTerminal", main)
        self.assertIn("pressTerminal", (SOURCE.parent / "text.js").read_text())


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class MachineOff(unittest.TestCase):
    """FA-105: an agent on a machine that is not added or not connected: Terminal and the chat say why."""
    floors = [{"id": "a", "machine": "node1"}, {"id": "b"}]

    def reason(self, address, state):
        script = PEEK + f"\nconsole.log(JSON.stringify(machineReason({json.dumps(address)}, {json.dumps(self.floors)}, {json.dumps(state)})));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-500:]
        return json.loads(out.stdout)

    def test_the_reason_line_replaces_the_attach_command(self):
        line = "machine node1 is not added: run hc machine add node1 <ssh-target>"
        self.assertEqual(self.reason("node1/t1", {"a": {"notReady": line}}), line)

    def test_a_node_that_is_only_not_ready_or_a_local_floor_gives_none(self):
        self.assertEqual(self.reason("node1/t1", {"a": {"notReady": "a: glab not installed"}}), "")
        self.assertEqual(self.reason("node1/t1", {"a": {"notReady": ""}}), "")
        self.assertEqual(self.reason("t9", {"b": {"notReady": "machine x is not added: run"}}), "")

    def test_the_panel_has_the_commands(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("cmd.floorState", main)
        self.assertIn("machineReason(agent.address", main)
        self.assertIn("floor-state", SOURCE.read_text())


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class AttachOpensOrSaysWhy(unittest.TestCase):
    """FA-118: a remote Terminal press opens once, is retried once when no attach shell appears, and says why when it still fails."""

    def go(self, appears):
        # `appears`: the polls (0-based) from which the attach shell exists; None never
        script = SOURCE.read_text().replace("export ", "") + f"""
let opens = 0, polls = 0;
const appears = {json.dumps(appears)};
openAttach(async () => {{ opens++; }}, async () => (appears !== null && polls++ >= appears ? [{{ address: "t9" }}] : (polls++, [])), async () => {{}}, 2)
  .then((r) => console.log(JSON.stringify({{ opens, r }})));"""
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-500:]
        return json.loads(out.stdout)

    def test_a_shell_that_appears_is_one_open(self):
        got = self.go(0)
        self.assertEqual((got["opens"], got["r"]["ok"]), (1, True))

    def test_a_missing_shell_is_retried_once(self):
        got = self.go(None)
        self.assertEqual(got["opens"], 2)
        self.assertFalse(got["r"]["ok"])
        self.assertIn("did not open", got["r"]["why"])

    def test_the_press_uses_it_and_frees_the_guard(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("openAttach(", main)
        self.assertIn("this.attaching.delete", main)
