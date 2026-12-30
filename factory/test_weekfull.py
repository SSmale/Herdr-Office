"""BL-166: a full week stops everything: nothing wakes, nothing nudges, every message waits."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import budget
import desk
import guard
import holding
import replies
import timer

NOW = 1_000_000
RESET = NOW + 3 * 86400


class WeekFull(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.f = Path(d.name)
        (self.f / "state").mkdir()
        (self.f / "my").mkdir()
        self.told = []
        self.config({})

    def config(self, week):
        (self.f / "my" / "budget.json").write_text(json.dumps({"week": week, "floors": {}, "paces": {}}))

    def week(self, pct, reset=RESET):
        (self.f / "state" / "limits.json").write_text(json.dumps({"seven_day": {"used_percentage": pct, "resets_at": reset}}))

    def tell(self, to, message):
        self.told.append((to, message))
        return True

    def send(self, to, text, now=NOW):
        return guard.held_send(f'hc send {to} "{text}"', "a-dev", self.f, now)

    def test_predicate_uses_the_ceiling_not_the_pace_and_the_default_99(self):
        limits = {"seven_day": {"used_percentage": 98, "resets_at": RESET}}
        self.assertFalse(budget.week_full({}, limits, NOW))
        self.assertTrue(budget.week_full({"week": {"max": 95}}, limits, NOW))
        limits["seven_day"]["used_percentage"] = 99
        self.assertTrue(budget.week_full({}, limits, NOW))
        self.assertFalse(budget.week_full({"week": {"ignore": True}}, limits, NOW))
        self.assertFalse(budget.week_full({}, limits, RESET + 1))  # reset
        self.assertFalse(budget.week_full({}, {}, NOW))

    def test_offline_mode_holds_like_a_full_week_until_switched_off(self):
        self.assertTrue(budget.week_full({"offline": True}, {}, NOW))
        self.assertFalse(budget.week_full({"offline": False}, {}, NOW))
        self.assertTrue(budget.week_full({"offline": True, "week": {"ignore": True}}, {}, NOW))  # the ignore does not lift it

    def test_cli_exits_0_only_when_full(self):
        for pct, code in ((100, 0), (10, 1)):
            self.week(pct, 9_999_999_999)
            with mock.patch.object(budget, "FACTORY", self.f), mock.patch.object(sys, "argv", ["budget.py", "week-full"]):
                with self.assertRaises(SystemExit) as out:
                    budget.main()
            self.assertEqual(out.exception.code, code)

    def test_every_agent_message_is_held_in_order_and_delivered_once_after_reset(self):
        self.week(100)
        for i, to in enumerate(("a-qa", "building-manager", "building-care")):
            self.assertIn("week is full", self.send(to, f"M{i}", NOW + i))
        self.assertEqual(len(holding.listing(self.f, ["a", "building"])), 3)
        self.assertEqual(holding.sweep(self.f, {"a"}, self.tell, NOW + 5), [])
        self.assertEqual(self.told, [])
        self.week(3)  # the reset
        self.assertEqual(len(holding.sweep(self.f, {"a"}, self.tell, NOW + 6)), 3)
        self.assertEqual([t for t, _ in self.told], ["a-qa", "building-manager", "building-care"])
        self.assertEqual(holding.sweep(self.f, {"a"}, self.tell, NOW + 7), [])

    def test_exempt_kinds_are_held_at_week_full_but_pass_at_the_five_hour_hold(self):
        kinds = (("a-dev", "TASK CI x"), ("a-dev", "FIX x: red"), ("a-manager", "HUMAN DIRECTION x"))
        self.week(100)
        for to, text in kinds:
            self.assertIsNotNone(self.send(to, text), (to, text))
        self.assertEqual(len(holding.listing(self.f, ["a"])), 3)
        self.week(10)
        (self.f / "state" / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": 90}}))
        for to, text in kinds:
            self.assertIsNone(self.send(to, text), (to, text))

    def test_ignore_holds_nothing(self):
        self.config({"ignore": True})
        self.week(100)
        self.assertIsNone(self.send("a-qa", "REVIEW x"))
        self.assertIsNone(self.send("building-manager", "x"))

    def test_panel_message_is_held_with_queue_panel_either_way_and_release_delivers_it(self):
        for queue in (True, False):
            self.week(100)
            (self.f / "my" / "budget.json").write_text(json.dumps({"queue_panel": queue, "floors": {}, "paces": {}}))
            self.told.clear()
            with mock.patch.object(desk, "FACTORY", self.f):
                self.assertTrue(desk.post(self.f, "a", f"hi {queue}", self.tell, NOW + queue, running={"a"}))
                self.assertEqual(self.told, [])
                held = [h for h in holding.listing(self.f, ["a"]) if f"hi {queue}" in (self.f / "inbox" / "a" / f"{h['id'].split('/')[1]}.md").read_text()]
                self.assertEqual(len(held), 1)
                self.assertTrue(holding.release(self.f, held[0]["id"], self.tell))
            self.assertEqual(len(self.told), 1)

    def test_a_panel_answer_is_held_and_desk_release_delivers_it(self):
        self.week(100)
        (self.f / "my" / ("floors" + ".json")).write_text(json.dumps({"floors": [{"id": "a"}]}))
        (self.f / "state" / "a").mkdir()
        (self.f / "state" / "a" / "questions.md").write_text("")
        q = {"id": "q1", "floor": "a", "from": "dev", "line": "a-dev: Which one?", "question": "Which one?", "choices": [], "why": ""}
        self.assertTrue(desk.record(self.f, q, "the first", self.tell, NOW, running={"a"}, mine=True))
        self.assertEqual(self.told, [])
        (item,) = holding.listing(self.f, ["a"])
        with mock.patch.object(desk, "FACTORY", self.f), mock.patch.object(desk, "tell", self.tell):
            self.assertEqual(desk.main(["release", item["id"]]), 0)  # the `desk.py release` command
        self.assertEqual([t for t, _ in self.told], ["a-dev"])
        self.assertEqual(holding.listing(self.f, ["a"]), [])

    def test_timer_tick_starts_nothing_at_week_full_and_resumes_after_reset(self):
        with mock.patch.object(timer, "FACTORY", self.f), mock.patch.object(timer, "refreshed") as marker, \
                mock.patch.object(timer, "send") as sent, mock.patch.object(timer, "resume", return_value=False), \
                mock.patch.object(timer.time, "time", return_value=NOW):
            self.week(100)
            timer.tick({})
            marker.assert_not_called()
            sent.assert_not_called()
            self.week(100, NOW - 1)  # reset
            timer.tick({})
            marker.assert_called_once()


if __name__ == "__main__":
    unittest.main()
