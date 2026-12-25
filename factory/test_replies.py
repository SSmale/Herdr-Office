import io
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
import health
import replies
import report


class Replies(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def post(self, text="build the thing", now=1000, heard=True):
        """Sends an inbox note and returns the file the manager is told about."""
        said = []
        desk.post(self.factory, "lamp", text, lambda name, message: said.append(message) or heard, now)
        return said[0].split(" ", 1)[1]

    def listed(self):
        return replies.listing(self.factory, ["lamp", "shop"])

    def test_a_waiting_message_is_chased_after_wait(self):
        self.post(now=1000)
        said = []
        send = lambda name, message: said.append((name, message)) or True
        replies.chase(self.factory, ["lamp"], send, now=1000 + replies.WAIT - 1)
        self.assertEqual(said, [])
        replies.chase(self.factory, ["lamp"], send, now=1000 + replies.WAIT)
        self.assertEqual([name for name, _ in said], ["lamp-manager"])
        self.assertIn("--re", said[0][1])

    def test_a_waiting_message_is_chased_again_after_another_wait_twice_at_most(self):
        self.post(now=1000)
        said = []
        send = lambda name, message: said.append((name, message)) or True
        w = replies.WAIT
        for at in (w, w + 1, w * 2 - 1, w * 2, w * 9):
            replies.chase(self.factory, ["lamp"], send, now=1000 + at)
        self.assertEqual(len(said), 2)

    def test_a_message_replied_to_between_chases_is_not_chased_again(self):
        stem = self.post(now=1000).rpartition("/")[2][:-3]
        said = []
        send = lambda name, message: said.append(name) or True
        replies.chase(self.factory, ["lamp"], send, now=1000 + replies.WAIT)
        replies.reply(self.factory, "lamp", [stem], "manager", "done")
        replies.chase(self.factory, ["lamp"], send, now=1000 + replies.WAIT * 3)
        self.assertEqual(len(said), 1)

    def test_a_waiting_message_to_another_agent_goes_to_the_manager(self):
        file = self.factory / "state" / "lamp" / "sent"
        said = []
        self.post(now=1000)
        for f in file.glob("*.json"):
            import json
            d = json.loads(f.read_text()); d["to"] = "dev"; f.write_text(json.dumps(d))
        replies.chase(self.factory, ["lamp"], lambda n, m: said.append((n, m)) or True, now=1000 + replies.WAIT)
        self.assertEqual(said[0][0], "lamp-manager")
        self.assertIn("to dev", said[0][1])
        self.assertIn("no answer needed", said[0][1])

    def test_a_chase_that_did_not_arrive_is_tried_again(self):
        self.post(now=1000)
        replies.chase(self.factory, ["lamp"], lambda *a: False, now=1000 + replies.WAIT)
        said = []
        replies.chase(self.factory, ["lamp"], lambda *a: said.append(a) or True, now=1000 + replies.WAIT)
        self.assertEqual(len(said), 1)

    def respond(self, heard=True, word="ANSWER"):
        q = {"id": "ab12", "floor": "lamp", "from": "dev", "question": "which colour? | Navy | Gold", "line": "- [ ] dev: which colour? | Navy | Gold"}
        (self.factory / "state" / "lamp").mkdir(parents=True, exist_ok=True)
        (self.factory / "state" / "lamp" / "questions.md").write_text(q["line"] + "\n")
        tell = lambda name, message: heard
        if word == "ANSWER":
            desk.answer(self.factory, q, "Gold", tell, 1000, panel=False)
        else:
            desk.dismiss(self.factory, q, tell, 1000)

    def test_a_sent_note_is_listed_without_a_reply(self):
        self.post(heard=False)  # kept even when the manager could not be told
        [item] = self.listed()
        self.assertEqual((item["floor"], item["to"], item["text"], item["reply"]), ("lamp", "manager", "build the thing", ""))

    def test_a_message_to_a_remote_floors_manager_is_listed_queued_by_default(self):  # FA-121
        for hold in (False, True):
            desk.post(self.factory, "beta", f"testing the flow {hold}", lambda name, message: True, 1000 + hold, running=["lamp"], hold=hold)
        rows = [(i["floor"], i["to"], i["held"]) for i in replies.listing(self.factory, ["lamp", "beta"])]
        self.assertEqual(rows, [("beta", "manager", True)] * 2)  # queued for the timer by default (UX-076), and listed

    def test_a_message_about_a_to_do_is_listed_so_its_reply_shows(self):
        todo = {"id": "cd34", "floor": "lamp", "from": "manager", "line": "- [ ] manager: tidy the checkout | it is behind"}
        said = []
        desk.reply(self.factory, todo, "do it for me", lambda name, message: said.append(message) or True, 1000)
        [item] = self.listed()
        self.assertEqual((item["to"], item["text"], item["reply"]), ("manager", "tidy the checkout → do it for me", ""))
        named = said[0].split(" ", 2)[1]
        self.assertEqual(replies.reply(self.factory, "lamp", [named], "manager", "done"), [])
        self.assertEqual(self.listed()[0]["reply"], "manager: done")

    def test_an_answer_is_listed_once_it_was_heard(self):
        self.respond(heard=False)
        self.assertEqual(self.listed(), [])
        self.respond()
        [item] = self.listed()
        self.assertEqual((item["to"], item["text"]), ("dev", "which colour? → Gold"))

    def test_an_answer_with_a_bare_reply_is_not_listed_but_one_that_says_more_is(self):
        self.respond()
        for said, shown in (("done", False), ("Ok.", False), ("carried on", False), ("I chose navy for the lid because the lamp base is gold, so it clashes", True)):
            replies.reply(self.factory, "lamp", [next(iter((self.factory / "state" / "lamp" / "sent").glob("*.json"))).name], "dev", said)
            self.assertEqual(self.listed()[0]["listed"], shown, said)

    def test_a_note_you_wrote_stays_listed_and_an_answer_with_no_reply_yet_too(self):
        self.post()
        self.assertTrue(self.listed()[0]["listed"])
        replies.reply(self.factory, "lamp", [next(iter((self.factory / "state" / "lamp" / "sent").glob("*.json"))).name], "manager", "done")
        self.assertTrue(self.listed()[0]["listed"])
        self.respond()
        self.assertTrue(next(x for x in self.listed() if "→" in x["text"])["listed"])

    def test_a_hidden_answer_is_found_in_history(self):
        self.respond()
        replies.reply(self.factory, "lamp", [next(iter((self.factory / "state" / "lamp" / "sent").glob("*.json"))).name], "dev", "done")
        text = "".join(f.read_text() for f in (self.factory / "state" / "lamp" / "history").glob("*.md"))
        self.assertIn("which colour? → Gold", text)

    def test_mark_all_as_read_drops_only_replied_items(self):
        answered, silent = self.post("first"), self.post("second", now=2000)
        replies.reply(self.factory, "lamp", [answered], "manager", "ok")
        replies.seen_all(self.factory, ["lamp", "shop"])
        self.assertEqual([x["text"] for x in self.listed()], ["second"])

    def test_dismissals_are_not_listed(self):
        self.respond(word="DISMISSED")
        self.assertEqual(self.listed(), [])

    def test_a_question_the_factory_closed_itself_is_not_listed(self):
        q = {"id": "cd34", "floor": "lamp", "from": "manager", "question": "Merge !4?", "line": "- [ ] manager: Merge !4?"}
        (self.factory / "state" / "lamp").mkdir(parents=True)
        (self.factory / "state" / "lamp" / "questions.md").write_text(q["line"] + "\n")
        with mock.patch.object(health, "FACTORY", self.factory), mock.patch.object(health.say, "send", return_value=True), \
             mock.patch.object(health, "request_state", return_value="merged"):
            self.assertEqual(health.close_settled({"lamp": {"path": "."}}, [q]), [])
        self.assertEqual(self.listed(), [])

    def test_a_report_that_names_it_is_its_reply(self):
        file = self.post()
        self.assertEqual(replies.reply(self.factory, "lamp", [file], "manager", "queued as FA-9"), [])
        self.assertEqual(self.listed()[0]["reply"], "manager: queued as FA-9")

    def test_the_file_name_alone_will_do(self):
        file = self.post()
        replies.reply(self.factory, "lamp", [Path(file).name], "manager", "ok")
        self.assertTrue(self.listed()[0]["reply"])

    def test_another_message_floor_or_nothing_leaves_it_alone(self):
        file = self.post()
        self.assertEqual(replies.reply(self.factory, "lamp", ["other.md"], "manager", "ok"), ["other.md"])
        self.assertEqual(replies.reply(self.factory, "shop", [file], "manager", "ok"), [file])
        self.assertEqual(replies.reply(self.factory, "lamp", [], "manager", "ok"), [])
        self.assertEqual(self.listed()[0]["reply"], "")

    def test_a_name_is_not_a_path_out_of_the_list(self):
        self.assertEqual(replies.reply(self.factory, "lamp", ["../..", ""], "manager", "ok"), ["../..", ""])

    def test_opening_a_reply_takes_it_off_and_leaves_the_others(self):
        first, second = self.post(now=1000), self.post("and another", now=2000)
        replies.reply(self.factory, "lamp", [first, second], "manager", "done")
        self.assertEqual([i["text"] for i in self.listed()], ["and another", "build the thing"])  # newest first
        self.assertTrue(replies.seen(self.factory, self.listed()[0]["id"]))
        self.assertEqual([i["text"] for i in self.listed()], ["build the thing"])

    def test_one_with_no_reply_stays_listed_when_opened(self):
        self.post()
        self.assertFalse(replies.seen(self.factory, self.listed()[0]["id"]))
        self.assertEqual(len(self.listed()), 1)


    def waiting(self, now):
        return [i["waiting"] for i in replies.listing(self.factory, ["lamp"], now)]

    def test_waiting_starts_15_minutes_after_sending_with_no_reply(self):
        self.post(now=1000)
        self.assertEqual(self.waiting(1000 + 899), [False])
        self.assertEqual(self.waiting(1000 + 900), [True])

    def test_an_answer_waits_from_when_it_was_given(self):
        self.respond()
        self.assertEqual((self.waiting(1899), self.waiting(1900)), ([False], [True]))

    def test_a_reply_replaces_waiting(self):
        file = self.post(now=1000)
        replies.reply(self.factory, "lamp", [file], "manager", "ok")
        self.assertEqual(self.waiting(9999), [False])

    def test_stop_waiting_is_for_good_and_a_later_reply_still_shows(self):
        file = self.post(now=1000)
        replies.stop(self.factory, self.listed()[0]["id"])
        self.assertEqual(self.waiting(9999), [False])
        replies.reply(self.factory, "lamp", [file], "manager", "ok")
        self.assertEqual((self.waiting(9999), self.listed()[0]["reply"]), ([False], "manager: ok"))

    def test_close_removes_a_message_from_the_list_and_history_keeps_it(self):
        self.post(now=1000)
        item = self.listed()[0]["id"]
        replies.close(self.factory, item)
        self.assertEqual([x["id"] for x in self.listed() if x["listed"]], [])
        self.assertTrue((self.factory / "state" / "lamp" / "sent").glob("*.json"))
        self.assertIn("build the thing", "".join(f.read_text() for f in (self.factory / "state" / "lamp" / "history").glob("*.md")))
        replies.close(self.factory, "lamp/gone")  # an unknown one does nothing

    def test_escalate_tells_the_floor_and_the_building_manager_and_marks_it(self):
        self.post(now=1000)
        item = self.listed()[0]["id"]
        said = []
        tell = lambda name, message: said.append((name, message)) or True
        ok, why = desk.escalate(self.factory, ["lamp"], item, tell, 1000 + 3600)
        self.assertTrue(ok)
        self.assertEqual([n for n, _ in said], ["lamp-manager", "building-manager"])
        self.assertIn("build the thing", said[0][1])
        self.assertIn("lamp", said[0][1])
        self.assertIn(item, desk.escalated(self.factory))
        self.assertEqual(self.listed()[0]["reply"], "")  # still open

    def test_a_second_escalate_is_refused_unless_asked_again(self):
        self.post(now=1000)
        item = self.listed()[0]["id"]
        said = []
        tell = lambda name, message: said.append(name) or True
        desk.escalate(self.factory, ["lamp"], item, tell, 2000)
        ok, why = desk.escalate(self.factory, ["lamp"], item, tell, 2001)
        self.assertFalse(ok)
        self.assertEqual(len(said), 2)
        self.assertTrue(desk.escalate(self.factory, ["lamp"], item, tell, 2002, again=True)[0])
        self.assertEqual(len(said), 4)

    def test_escalating_on_the_building_floor_has_one_recipient(self):
        desk.post(self.factory, "building", "hello", lambda n, m: True, 1000)
        item = replies.listing(self.factory, ["building"])[0]["id"]
        said = []
        desk.escalate(self.factory, ["building"], item, lambda n, m: said.append(n) or True, 2000)
        self.assertEqual(said, ["building-manager"])

    def test_nobody_reached_marks_nothing(self):
        self.post(now=1000)
        item = self.listed()[0]["id"]
        self.assertFalse(desk.escalate(self.factory, ["lamp"], item, lambda n, m: False, 2000)[0])
        self.assertNotIn(item, desk.escalated(self.factory))
        self.assertFalse(desk.escalate(self.factory, ["lamp"], "nope", lambda n, m: True, 2000)[0])

    def test_stopping_an_unknown_item_does_nothing(self):
        replies.stop(self.factory, "lamp/gone")
        replies.stop(self.factory, "")
        self.assertEqual(self.listed(), [])

    def test_one_stored_with_no_send_time_loads_and_is_not_waiting(self):
        replies.save(replies.path(self.factory, "lamp", "old.md"), {"to": "manager", "text": "hi", "reply": ""})
        self.assertEqual(self.waiting(10**10), [False])

    def remind(self, agent="manager", names=(), floor="lamp"):
        return replies.remind(self.factory, floor, agent, list(names))

    def test_an_unnamed_message_is_reminded_of_once(self):
        file = self.post()
        self.assertEqual(self.remind(), [(Path(file).name, "build the thing")])
        self.assertEqual(self.remind(), [])
        self.assertEqual(self.listed()[0]["reply"], "")

    def test_no_reminder_for_a_named_message_but_one_for_the_rest(self):
        first, second = self.post(now=1000), self.post("and another", now=2000)
        self.assertEqual(self.remind(names=[first]), [(Path(second).name, "and another")])

    def test_no_reminder_for_another_agent_or_floor_or_once_replied(self):
        file = self.post()
        self.assertEqual(self.remind("dev"), [])
        self.assertEqual(self.remind(floor="shop"), [])
        replies.reply(self.factory, "lamp", [file], "manager", "ok")
        self.assertEqual(self.remind(), [])

    def report(self, *args, agent="dev"):
        """Runs report.py as this agent of lamp. Returns what it refused with, or ""."""
        run = mock.Mock(return_value=mock.Mock(stdout='{"name": "lamp-%s"}' % agent))
        refused = io.StringIO()
        with mock.patch.object(report, "__file__", str(self.factory / "report.py")), mock.patch.object(report.subprocess, "run", run), \
             mock.patch.object(report.say, "send"), mock.patch.object(sys, "argv", ["report.py", *args]), \
             mock.patch.dict("os.environ", {"HC_TERMINAL_ID": "t1"}), redirect_stdout(io.StringIO()), redirect_stderr(refused):
            try:
                report.main()
            except SystemExit:
                return refused.getvalue()
        return ""

    def state_files(self):
        return {p.name: p.read_text() for p in (self.factory / "state" / "lamp").glob("*.md")}

    def test_a_long_reply_in_one_lump_is_refused_and_file_names_are_written_in_full(self):
        self.respond()
        [file] = (self.factory / "inbox" / "lamp").glob("*-answer.md")
        self.assertIn("one line per point", self.report("done", "word " * 60, "--re", file.name))
        (self.factory / "ideas.md").write_text("x")
        self.assertEqual(self.report("done", "- built\n- see factory/ideas.md and factory/gone.md", "--re", file.name), "")
        [item] = replies.listing(self.factory, ["lamp"])
        self.assertIn(f"- see {self.factory.resolve()}/ideas.md and factory/gone.md", item["reply"])

    def test_a_report_that_leaves_a_message_unnamed_is_refused_once_and_writes_nothing(self):
        self.respond()
        [file] = (self.factory / "inbox" / "lamp").glob("*-answer.md")
        before = self.state_files()
        args = ("done", "built", "--note", "a finding", "--ask", "why? | why: it matters | a (recommended): this | b: that")
        refused = self.report(*args)
        self.assertIn(file.name, refused)
        self.assertIn("which colour? → Gold", refused)
        self.assertIn("add `--re <file>` if this report replies to it, otherwise run the same command again", refused)
        self.assertEqual(self.state_files(), before)
        self.assertEqual(self.report(*args), "")
        self.assertIn("a finding", self.state_files()["notes.md"])
        self.assertEqual(self.listed()[0]["reply"], "")

    def test_a_fresh_answer_named_in_the_report_shows_as_replied(self):
        self.respond()
        [file] = (self.factory / "inbox" / "lamp").glob("*-answer.md")
        self.assertEqual(self.report("done", "built", "--re", str(file)), "")
        self.assertEqual(self.listed()[0]["reply"], "dev: built")

    def test_a_replied_message_is_no_longer_new(self):
        file = Path(self.post())
        replies.reply(self.factory, "lamp", [file.name], "manager", "done")
        self.assertIn("\nstatus: replied\n", file.read_text())

    def inbox_file(self, floor="lamp", name="2026-01-01T00-00-00-done.md", text="DONE build finished"):
        file = self.factory / "inbox" / floor / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"---\nfloor: {floor}\nstatus: new\n---\n\n{text}\n")
        return file

    def test_re_accepts_an_inbox_file_with_no_sent_item(self):
        file = self.inbox_file()
        self.assertEqual(self.report("done", "ok", "--re", file.name), "")
        [item] = self.listed()
        self.assertEqual(item["reply"], "dev: ok")
        self.assertIn("DONE build finished", item["text"])
        self.assertIn("\nstatus: replied\n", file.read_text())

    def test_re_refuses_another_floor_or_a_path_outside_inbox(self):
        other = self.inbox_file("shop", "x.md")
        outside = self.factory / "x.md"
        outside.write_text("x")
        for name in (str(other), str(outside), "../shop/x.md"):
            self.assertEqual(replies.reply(self.factory, "lamp", [name], "dev", "ok"), [name])
        self.assertEqual(self.listed(), [])

    def test_blocked_with_nothing_for_the_human_is_refused_once(self):
        refused = self.report("blocked", "stuck")
        self.assertIn("blocked", refused)
        self.assertIn("--ask", refused)
        self.assertEqual(self.report("blocked", "stuck"), "")

    def test_blocked_with_an_ask_todo_drop_or_colleague_note_passes(self):
        for extra in (["--ask", "why? | why: it matters | a (recommended): this | b: that"],
                      ["--todo", "do it | because | 1) go | you see it"], ["--drop", "old words"],
                      ["--note", "waiting on lamp-dev for the fix"]):
            self.assertEqual(self.report("blocked", "stuck " + extra[0], *extra), "", extra)
        self.assertIn("--ask", self.report("blocked", "stuck", "--note", "no colleague here"))

    def output(self, *args, agent="dev"):
        run = mock.Mock(return_value=mock.Mock(stdout='{"name": "lamp-%s"}' % agent))
        out = io.StringIO()
        with mock.patch.object(report, "__file__", str(self.factory / "report.py")), mock.patch.object(report.subprocess, "run", run), \
             mock.patch.object(report.say, "send"), mock.patch.object(sys, "argv", ["report.py", *args]), \
             mock.patch.dict("os.environ", {"HC_TERMINAL_ID": "t1"}), redirect_stdout(out), redirect_stderr(io.StringIO()):
            report.main()
        return out.getvalue()

    def test_the_report_lists_the_agents_own_unanswered_items(self):
        replies.sent(self.factory, "lamp", "a.md", "dev", "please paint it blue", 1000)
        replies.save(replies.path(self.factory, "lamp", "a.md"), {**self.listed()[0], "reminded": True})
        replies.sent(self.factory, "lamp", "b.md", "manager", "for someone else", 1000)
        state = self.factory / "state" / "lamp"
        (state / "questions.md").write_text("- [ ] dev: which colour?\n- [ ] manager: other\n- [x] dev: old\n")
        out = self.output("done", "ok")
        self.assertIn("a.md", out)
        self.assertIn("please paint it blue", out)
        self.assertIn("which colour?", out)
        self.assertNotIn("for someone else", out)
        self.assertNotIn("other", out.replace("another", ""))


if __name__ == "__main__":
    unittest.main()


class FollowUp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def go(self, tell, to="dev", reply="dev: done, which colour?"):
        return desk.follow_up(self.factory, "lamp", to, "Make it red", reply, "Blue please", tell, 2000)

    def test_it_goes_to_the_same_agent_with_the_earlier_exchange(self):
        said = []
        self.assertTrue(self.go(lambda name, message: said.append((name, message)) or True))
        self.assertEqual([n for n, _ in said], ["lamp-dev"])
        file = Path(said[0][1].split(" ", 1)[1])
        body = file.read_text()
        for part in ("Make it red", "dev: done, which colour?", "Blue please"):
            self.assertIn(part, body)

    def test_it_is_listed_to_whoever_got_it(self):
        self.go(lambda name, message: True)
        (item,) = replies.listing(self.factory, ["lamp"])
        self.assertEqual((item["to"], item["reply"], item["text"]), ("dev", "", "Blue please"))

    def test_an_agent_that_cannot_be_reached_hands_it_to_the_manager(self):
        said = []
        self.assertTrue(self.go(lambda name, message: said.append(name) or name == "lamp-manager"))
        self.assertEqual(said, ["lamp-dev", "lamp-manager"])
        self.assertEqual(replies.listing(self.factory, ["lamp"])[0]["to"], "manager")

    def test_nobody_reached_leaves_nothing_behind(self):
        self.assertFalse(self.go(lambda name, message: False))
        self.assertEqual(replies.listing(self.factory, ["lamp"]), [])
        self.assertEqual(list((self.factory / "inbox").glob("**/*.md")), [])

    def test_empty_text_is_not_sent(self):
        self.assertFalse(desk.follow_up(self.factory, "lamp", "dev", "a", "b", "  ", lambda *a: True, 2000))
