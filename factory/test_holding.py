import json
import tempfile
import unittest
from pathlib import Path

import holding as mailbox
import desk
import replies


class Mailbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.f = Path(self.dir.name)
        (self.f / "state").mkdir()
        self.told = []

    def tearDown(self):
        self.dir.cleanup()

    def tell(self, name, message):
        self.told.append((name, message))
        return True

    def limits(self, pct):
        (self.f / "state" / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": pct}}))

    def test_off_floor_holds_and_wakes_nobody(self):
        ok = desk.post(self.f, "a", "hi", self.tell, 0, running=set())
        self.assertTrue(ok)
        self.assertEqual(self.told, [])
        self.assertEqual([h["id"].split("/")[0] for h in mailbox.listing(self.f, ["a"])], ["a"])

    def test_post_to_the_analyst_is_addressed_to_the_analyst(self):
        desk.post(self.f, "a", "Comment on T-1", self.tell, 0, running={"a"}, role="ba")
        held = next((self.f / "inbox" / "a").glob("*.md")).read_text()
        self.assertIn("to: a-ba", held)

    def test_over_the_limit_holds_a_running_floor_and_timer_releases_when_under(self):
        self.limits(80)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(self.told, [])
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [])
        self.limits(50)
        self.assertEqual(len(mailbox.sweep(self.f, {"a"}, self.tell)), 1)
        self.assertEqual(self.told[0][0], "a-manager")
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_send_now_delivers_at_once(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        item = mailbox.listing(self.f, ["a"])[0]["id"]
        self.assertTrue(mailbox.release(self.f, item, self.tell))
        self.assertEqual(len(self.told), 1)

    def setting(self, **kw):
        (self.f / "my").mkdir(exist_ok=True)
        (self.f / "my" / "budget.json").write_text(json.dumps(kw))

    def test_queued_by_default_and_the_timer_sends_it_next_minute(self):
        self.limits(10)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(self.told, [])
        self.assertEqual(len(mailbox.sweep(self.f, {"a"}, self.tell)), 1)
        self.assertEqual(len(self.told), 1)

    def test_send_now_sends_a_queued_message_at_once(self):
        self.limits(10)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertTrue(mailbox.release(self.f, mailbox.listing(self.f, ["a"])[0]["id"], self.tell))
        self.assertEqual(len(self.told), 1)

    def test_three_messages_go_as_one_in_order_and_each_agent_gets_one(self):
        self.limits(10)
        for i, n in enumerate(("one", "two", "three")):
            desk.post(self.f, "a", n, self.tell, i, running={"a"})
        mailbox.hold_agent(self.f, "a-dev", "a-qa", "for qa", 5)
        self.assertEqual(len(mailbox.sweep(self.f, {"a"}, self.tell)), 4)
        self.assertEqual(len(self.told), 2)
        mgr = dict(self.told)["a-manager"]
        self.assertTrue(mgr.index("00-00-00.md") < mgr.index("00-00-01.md") < mgr.index("00-00-02.md"))
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_a_failed_batch_leaves_all_held(self):
        self.limits(10)
        for i in range(3):
            desk.post(self.f, "a", f"m{i}", self.tell, i, running={"a"})
        self.assertEqual(mailbox.sweep(self.f, {"a"}, lambda to, m: False), [])
        self.assertEqual(len(mailbox.listing(self.f, ["a"])), 3)

    def test_queue_panel_false_sends_at_once(self):
        self.limits(10)
        self.setting(queue_panel=False)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(len(self.told), 1)
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_snailmail_is_held_on_a_running_floor_under_the_limit_and_send_now_delivers_it(self):
        self.limits(10)
        self.setting(queue_panel=False)
        desk.post(self.f, "a", "later", self.tell, 0, running={"a"}, hold=True)
        self.assertEqual(self.told, [])
        self.assertEqual(len(mailbox.listing(self.f, ["a"])), 1)
        self.assertTrue(mailbox.release(self.f, mailbox.listing(self.f, ["a"])[0]["id"], self.tell))
        self.assertEqual(len(self.told), 1)

    def test_not_held_when_floor_runs_and_usage_is_low(self):
        self.limits(10)
        self.setting(queue_panel=False)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(len(self.told), 1)
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_a_reply_clears_held_and_send_now_then_does_nothing(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        item = mailbox.listing(self.f, ["a"])[0]["id"]
        replies.reply(self.f, "a", [item.partition("/")[2]], "manager", "done")
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])
        self.assertIn("status: replied", (self.f / "inbox" / f"{item}.md").read_text())
        self.assertFalse(mailbox.release(self.f, item, self.tell))
        self.limits(10)
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [])
        self.assertEqual(self.told, [])

    def test_the_same_text_received_by_the_manager_clears_the_held_copy(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        desk.note(self.f, "a", "hi", 5)  # the manager's hook saw the text
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])
        self.limits(10)
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [])

    def test_a_different_text_stays_held(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        desk.note(self.f, "a", "other", 5)
        self.assertEqual(len(mailbox.listing(self.f, ["a"])), 1)


class Cancel(Mailbox):
    def queue(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        return mailbox.listing(self.f, ["a"])[0]["id"]

    def test_a_cancelled_message_is_never_delivered_by_the_timer_or_send_now(self):
        item = self.queue()
        self.assertTrue(mailbox.cancel(self.f, item))
        self.limits(0)
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [])
        self.assertFalse(mailbox.release(self.f, item, self.tell))
        self.assertEqual(self.told, [])
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_the_cancelled_file_is_kept_with_its_status(self):
        item = self.queue()
        mailbox.cancel(self.f, item)
        file = self.f / "inbox" / "a" / f"{item.partition('/')[2]}.md"
        self.assertEqual(mailbox.head(file)["status"], "cancelled")
        self.assertIn("hi", file.read_text())

    def test_only_a_held_message_can_be_cancelled(self):
        item = self.queue()
        mailbox.release(self.f, item, self.tell)
        self.assertFalse(mailbox.cancel(self.f, item))
        self.assertFalse(mailbox.cancel(self.f, "a/nothing"))

    def test_undo_puts_it_back_as_held(self):
        item = self.queue()
        mailbox.cancel(self.f, item)
        self.assertTrue(mailbox.restore(self.f, item))
        self.assertEqual([h["id"] for h in mailbox.listing(self.f, ["a"])], [item])
        self.limits(0)
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [item])

    def test_the_sent_list_marks_it_cancelled(self):
        item = self.queue()
        mailbox.cancel(self.f, item)
        row = next(r for r in replies.listing(self.f, ["a"]) if r["id"] == item)
        self.assertTrue(row["cancelled"])
        self.assertFalse(row["held"])


if __name__ == "__main__":
    unittest.main()


class ReleaseReasons(Mailbox):
    def held(self):
        desk.post(self.f, "a", "hi", self.tell, 0, running=set())
        return mailbox.listing(self.f, ["a"])[0]["id"]

    def test_each_reason_is_told_apart(self):
        item = self.held()
        self.assertEqual(mailbox.release_why(self.f, item, lambda n, m: False), "not running")
        self.assertEqual(mailbox.release_why(self.f, item, lambda n, m: False, lambda n: "prompt open"), "prompt open")
        self.assertEqual(mailbox.release_why(self.f, item, self.tell), "sent")
        self.assertEqual(mailbox.release_why(self.f, item, self.tell), "gone")  # already sent: a stale row
        self.assertEqual(mailbox.release_why(self.f, "a/nothing", self.tell), "gone")

    def test_the_words_say_what_to_do(self):
        self.assertIn("answer it first", desk.RELEASE_SAYS["prompt open"])
        self.assertIn("start it", desk.RELEASE_SAYS["not running"])
        self.assertEqual(mailbox.who(self.f, self.held()), "manager")
