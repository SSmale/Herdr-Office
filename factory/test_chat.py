import json
import os
import subprocess
import sys
import time
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chat

TOKEN = "ghp_" + "A" * 30


def user(text, uuid, parent=None, **more):
    return json.dumps({"type": "user", "uuid": uuid, "parentUuid": parent, "message": {"content": text}, **more})


def assistant(blocks, uuid, parent=None, **more):
    return json.dumps({"type": "assistant", "uuid": uuid, "parentUuid": parent, "message": {"content": blocks}, **more})


def write_session(folder, name, agent, texts, stamp="2026-01-01T10:00:00.000Z"):
    folder.mkdir(parents=True, exist_ok=True)
    rows = [json.dumps({"type": "system", "agentName": agent, "timestamp": stamp})]
    rows += [user(t, f"{name}{i}", f"{name}{i - 1}" if i else None) for i, t in enumerate(texts)]
    (folder / f"{name}.jsonl").write_text("\n".join(rows))


class Kept(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home, self.state = Path(self.tmp.name) / "home", Path(self.tmp.name) / "state"
        self.project = chat.project_dir("/work", self.home)

    def page(self):
        return chat.chat("dev", "/work", home=self.home, floor="f", state=self.state)

    def test_earlier_entries_survive_a_clear(self):
        write_session(self.project, "one", "dev", ["before the clear " + TOKEN])
        self.assertEqual([e["text"] for e in self.page()["entries"]], ["before the clear " + TOKEN])
        (self.project / "one.jsonl").unlink()  # /clear: the old session is gone
        write_session(self.project, "two", "dev", ["after"], "2026-01-02T10:00:00.000Z")
        got = self.page()["entries"]
        self.assertEqual([e.get("text") for e in got], ["before the clear " + TOKEN, "", "after"])
        self.assertEqual(got[1]["kind"], "session")

    def test_kept_only_under_state_and_ignored_by_git(self):
        write_session(self.project, "one", "dev", ["hi"])
        self.page()
        files = [p for p in Path(self.tmp.name).rglob("*.json")]
        self.assertTrue(files and all(self.state in p.parents for p in files))
        repo = Path(__file__).resolve().parent.parent
        out = subprocess.run(["git", "check-ignore", "-q", "factory/state/f/chat/dev/one.json"], cwd=repo)
        self.assertEqual(out.returncode, 0)

    def test_no_floor_keeps_nothing(self):
        write_session(self.project, "one", "dev", ["hi"])
        chat.chat("dev", "/work", home=self.home)
        self.assertFalse(self.state.exists())

    def test_old_entries_are_removed(self):
        write_session(self.project, "one", "dev", ["old"])
        self.page()
        (self.project / "one.jsonl").unlink()
        kept = next(self.state.rglob("one.json"))
        old = time.time() - 40 * 86400
        os.utime(kept, (old, old))
        self.assertFalse(self.page()["found"])
        self.assertFalse(kept.exists())

    def test_newest_200_of_the_kept_history(self):
        write_session(self.project, "one", "dev", [f"m{i}" for i in range(250)])
        self.page()
        (self.project / "one.jsonl").unlink()
        got = self.page()
        self.assertEqual((len(got["entries"]), got["start"], got["more"]), (200, 50, True))


class Chat(unittest.TestCase):
    def test_hc_tags_become_a_from_line(self):
        out = chat.entries([user('<hc from="t15q herdr-manager">HERDR MERGED UX-011</hc>', "1"),
                            user('<hc from="t160 building-care">a</hc>\n<hc from="x y">b</hc>', "2", "1")])
        self.assertEqual([e["text"] for e in out], ["HERDR MERGED UX-011", "a\nFrom y: b"])
        self.assertEqual([e.get("from") for e in out], ["herdr-manager", "building-care"])

    def test_plain_turn_has_no_sender_and_a_mid_text_header_does_not_count(self):
        out = chat.entries([user("hello", "1", timestamp="2026-01-01T10:00:00Z"),
                            user('see <hc from="t1 dev">x</hc>', "2", "1"),
                            assistant([{"type": "text", "text": '<hc from="t1 dev">y</hc>'}], "3", "2")])
        self.assertEqual([e.get("from") for e in out], [None, None, None])
        self.assertEqual(out[0]["at"], "2026-01-01T10:00:00Z")
        self.assertNotIn("at", out[1])
        self.assertEqual(out[1]["text"], "see From dev: x")

    def test_says_writes_and_tool_lines(self):
        out = chat.entries([
            user("do it", "1"),
            assistant([{"type": "thinking", "thinking": "hmm"}, {"type": "text", "text": "ok"},
                       {"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "ls\n  -la"}}], "2", "1"),
            json.dumps({"type": "user", "uuid": "3", "parentUuid": "2", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t", "is_error": True, "content": "x" * 5000}]}}),
        ])
        self.assertEqual([(e["kind"], e["text"]) for e in out], [("said", "do it"), ("wrote", "ok"), ("tool", "Bash ls -la")])
        self.assertTrue(out[2]["failed"])
        self.assertEqual(out[2]["output"], "x" * 5000)

    def test_leaves_out_injected_sidechain_and_rewound(self):
        out = chat.entries([
            user("first", "1"),
            user("<system-reminder>secret</system-reminder>", "2", "1"),
            user("meta", "3", "1", isMeta=True),
            assistant([{"type": "text", "text": "side"}], "4", "1", isSidechain=True),
            user("rewound", "5", "1"),
            user("kept", "6", "1"),
            user("<local-command-caveat>c</local-command-caveat>", "7", "6"),
            user("Real<system-reminder>hidden</system-reminder> text", "8", "7"),
        ])
        self.assertEqual([e["text"] for e in out], ["first", "kept", "Real text"])

    def test_running_tool_is_the_last_call_without_a_result(self):
        call = lambda i, name, **more: assistant([{"type": "tool_use", "id": i, "name": name, "input": {"command": "make check " + TOKEN}}], "u" + i, **more)
        result = lambda i: json.dumps({"type": "user", "uuid": "r" + i, "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": "ok"}]}})
        lines = [user("go", "0"), call("a", "Read", timestamp="2026-01-01T10:00:00.000Z"), result("a"),
                 call("b", "Bash", timestamp="2026-01-01T10:00:05.000Z")]
        running = chat.running(lines)
        self.assertEqual((running["name"], running["since"]), ("Bash", "2026-01-01T10:00:05.000Z"))
        self.assertNotIn(TOKEN, running["text"])
        self.assertIsNone(chat.running(lines + [result("b")]))  # the result arrived: it clears
        self.assertIsNone(chat.running([user("go", "0")]))
        self.assertIsNone(chat.running(["{half"]))

    def test_tokens_in_a_subject_go(self):
        out = chat.entries([assistant([{"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": f"curl {TOKEN}"}}], "1")])
        self.assertNotIn(TOKEN, out[0]["text"])

    def test_long_message_is_cut_with_a_note(self):
        out = chat.entries([user("y" * (chat.CUT + 5), "0")] + [assistant([{"type": "text", "text": str(i)}], str(i + 1), str(i)) for i in range(250)])
        self.assertEqual(len(out), 251)
        long = chat.entries([user("y" * (chat.CUT + 5), "0")])[0]
        self.assertTrue(long["cut"])
        self.assertLessEqual(len(long["text"]), chat.CUT)

    def test_a_300_character_line_and_a_200_line_result_come_whole(self):
        long = "x" * 300
        out = chat.entries([user(long, "0"), assistant([{"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": long}}], "1", "0"),
                            user([{"type": "tool_result", "tool_use_id": "a", "content": [{"type": "text", "text": "\n".join(f"line {i}" for i in range(200))}]}], "2", "1")])
        self.assertEqual(out[0]["text"], long)
        self.assertEqual(out[1]["text"], "Bash " + long)
        self.assertEqual(len(out[1]["output"].splitlines()), 200)
        self.assertNotIn("output", chat.entries([assistant([{"type": "tool_use", "id": "a", "name": "Read", "input": {}}], "1")])[0])

    def test_a_result_loses_its_tokens(self):
        out = chat.entries([assistant([{"type": "tool_use", "id": "a", "name": "Bash", "input": {}}], "1"),
                            user([{"type": "tool_result", "tool_use_id": "a", "content": f"got {TOKEN}"}], "2", "1")])
        self.assertNotIn(TOKEN, out[0]["output"])

    def test_paths_are_those_of_files_that_exist(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docs").mkdir()
            full = str(Path(d, "docs", "a.md"))
            Path(full).write_text("x")
            out = chat.entries([user("see docs/a.md, docs/nope.md, docs/a.md, " + full + " and e.g. 1.5", "1", cwd=d)])
            self.assertEqual(out[0]["paths"], [{"text": "docs/a.md", "path": full}, {"text": full, "path": full}])
            self.assertEqual(chat.entries([user("docs/a.md", "1")])[0]["paths"], [])

    def test_bad_lines_are_skipped(self):
        out = chat.entries(["{half", "[]", "null", json.dumps({"type": "user", "message": 5}),
                            assistant([{"type": "tool_use"}, "x", {"type": "text", "text": 4}], "1"), user("fine", "2", "1")])
        self.assertEqual([e["text"] for e in out], ["tool", "fine"])

    def test_finds_the_newest_transcript_naming_the_agent(self):
        with tempfile.TemporaryDirectory() as home:
            folder = chat.project_dir("/work/a.b", home)
            folder.mkdir(parents=True)
            named = lambda n: json.dumps({"type": "agent-name", "agentName": n}) + "\n" + user(n, "1") + "\n"
            (folder / "old.jsonl").write_text(named("lamp-dev"))
            (folder / "other.jsonl").write_text(named("lamp-qa"))
            (folder / "new.jsonl").write_text(named("lamp-dev"))
            import os
            os.utime(folder / "old.jsonl", (1, 1))
            os.utime(folder / "other.jsonl", (9e8, 9e8))
            self.assertEqual(chat.transcript("lamp-dev", "/work/a.b", home).name, "new.jsonl")
            self.assertEqual(chat.chat("lamp-dev", "/work/a.b", home)["entries"][0]["text"], "lamp-dev")
            self.assertIsNone(chat.chat("lamp-dev", "/work/a.b", home)["running"])
            self.assertEqual(chat.chat("nobody", "/work/a.b", home), {"found": False, "entries": []})

    def test_every_session_of_the_agent_is_one_history_with_dividers(self):
        import os
        with tempfile.TemporaryDirectory() as home:
            folder = chat.project_dir("/work/a.b", home)
            folder.mkdir(parents=True)
            named = lambda n, at, text: "\n".join([json.dumps({"type": "agent-name", "agentName": n}),
                                                  user(text, text, timestamp=at)]) + "\n"
            (folder / "b.jsonl").write_text(named("lamp-dev", "2026-01-02T00:00:00Z", "second"))
            (folder / "a.jsonl").write_text(named("lamp-dev", "2026-01-01T00:00:00Z", "first"))
            (folder / "x.jsonl").write_text(named("lamp-qa", "2026-01-01T12:00:00Z", "other"))
            os.utime(folder / "a.jsonl", (9e8, 9e8))  # file times do not decide the order
            got = chat.chat("lamp-dev", "/work/a.b", home)
            self.assertEqual([(e["kind"], e["text"]) for e in got["entries"]],
                             [("said", "first"), ("session", ""), ("said", "second")])
            self.assertEqual(got["entries"][1]["since"], "2026-01-02T00:00:00Z")
            self.assertEqual(got["start"], 0)
            self.assertFalse(got["more"])

    def test_pages_of_200_go_back_with_before(self):
        with tempfile.TemporaryDirectory() as home:
            folder = chat.project_dir("/w", home)
            folder.mkdir(parents=True)
            rows = [json.dumps({"agentName": "a-dev"})] + [user(str(i), str(i), str(i - 1) if i else None) for i in range(450)]
            (folder / "s.jsonl").write_text("\n".join(rows) + "\n")
            newest = chat.chat("a-dev", "/w", home)
            self.assertEqual((newest["start"], len(newest["entries"]), newest["more"]), (250, 200, True))
            self.assertEqual(newest["entries"][-1]["text"], "449")
            older = chat.chat("a-dev", "/w", home, before=250)
            self.assertEqual((older["start"], len(older["entries"]), older["more"]), (50, 200, True))
            self.assertEqual(older["entries"][-1]["text"], "249")
            last = chat.chat("a-dev", "/w", home, before=50)
            self.assertEqual((last["start"], len(last["entries"]), last["more"]), (0, 50, False))
            self.assertNotIn("running", older)


class RemoteChat(unittest.TestCase):
    FLOORS = [{"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}]

    def test_runs_chat_on_the_node_for_the_agents_name(self):
        seen = []

        def run(argv):
            seen.append(argv)
            return '{"name": "alpha-manager"}' if argv[0] == "get" else '{"found": true, "entries": []}'
        out = chat.remote_chat("node1/t4", self.FLOORS, run, before=7)
        self.assertEqual(out, '{"found": true, "entries": []}')
        self.assertEqual(seen[1], ["exec", "--on", "node1", "--cwd", "/w/alpha", "python3", "-I", "/f/factory/chat.py", "json", "alpha-manager", "--before", "7"])

    def test_unknown_machine_or_unreachable_node_gives_nothing(self):
        self.assertIsNone(chat.remote_chat("node9/t1", self.FLOORS, lambda a: "{}"))
        self.assertIsNone(chat.remote_chat("node1/t1", self.FLOORS, lambda a: None))


if __name__ == "__main__":
    unittest.main()
