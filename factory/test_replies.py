import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
import health
import replies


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

    def test_an_answer_is_listed_once_it_was_heard(self):
        self.respond(heard=False)
        self.assertEqual(self.listed(), [])
        self.respond()
        [item] = self.listed()
        self.assertEqual((item["to"], item["text"]), ("dev", "which colour? → Gold"))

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

    def test_stopping_an_unknown_item_does_nothing(self):
        replies.stop(self.factory, "lamp/gone")
        replies.stop(self.factory, "")
        self.assertEqual(self.listed(), [])

    def test_one_stored_with_no_send_time_loads_and_is_not_waiting(self):
        replies.save(replies.path(self.factory, "lamp", "old.md"), {"to": "manager", "text": "hi", "reply": ""})
        self.assertEqual(self.waiting(10**10), [False])


if __name__ == "__main__":
    unittest.main()
