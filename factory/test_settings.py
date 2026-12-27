import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget
import history
import settings

BASE = {"paces": {"off": None, "manual": {"five_hour_max": 70, "nudge_minutes": None, "five_hour_head_start": 10},
                  "fast": {"five_hour_max": 95, "nudge_minutes": 5, "five_hour_head_start": 10}},
        "floors": {"a": {"pace": "manual", "weight": 1}, "b": {"pace": "off", "weight": 2, "then": {"pace": "fast", "at": 5}}},
        "week": {"max": 95, "head_start": 10, "ignore": False}, "backups": ["b"]}


class Settings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "budget.json"
        self.state = Path(self.dir.name) / "state"
        self.path.write_text(json.dumps(BASE, indent=2) + "\n")

    def tearDown(self):
        self.dir.cleanup()

    def put(self, key, value, now=1000, reset=5000):
        return settings.change(self.path, key, value, now, reset, self.state)

    def read(self):
        return json.loads(self.path.read_text())

    def test_view_has_a_rules_row_per_floor(self):
        v = settings.view(BASE, {}, 1000, {"floors": [{"id": "a", "local": True, "gh_token": "keychain:x"}]})
        self.assertEqual([r["id"] for r in v["rules"]], ["a"])
        self.assertNotIn("keychain", json.dumps(v))
        self.assertEqual(settings.view(BASE, {}, 1000)["rules"], [])

    def test_a_change_touches_only_its_key(self):
        self.put("floor.a.pace", "fast")
        want = json.loads(json.dumps(BASE))
        want["floors"]["a"]["pace"] = "fast"
        self.assertEqual(self.read(), want)

    def test_keeps_other_keys_of_the_floor(self):
        self.put("floor.b.weight", "3")
        self.assertEqual(self.read()["floors"]["b"], {"pace": "off", "weight": 3, "then": {"pace": "fast", "at": 5}})

    def test_week_values(self):
        self.put("week.max", "80")
        self.put("week.head_start", "5.5")
        self.assertEqual(self.read()["week"], {"max": 80, "head_start": 5.5, "ignore": False})

    def test_refuses_bad_values_and_writes_nothing(self):
        for key, value in [("floor.a.pace", "warp"), ("floor.a.weight", "abc"), ("floor.a.weight", "0"), ("floor.a.weight", "-1"),
                           ("floor.a.weight", "11"), ("floor.a.weight", "nan"), ("floor.a.weight", "inf"), ("week.max", "101"), ("week.max", "0"),
                           ("week.head_start", "-1"), ("week.head_start", "101"), ("week.ignore", "maybe"), ("floor.zzz.pace", "fast")]:
            with self.subTest(key=key, value=value):
                with self.assertRaises(settings.Refused):
                    self.put(key, value)
        self.assertEqual(self.read(), BASE)

    def test_refuses_what_is_not_editable(self):
        for key in ["guard.rules", "opus_daily_tokens", "paces.fast.five_hour_max", "floor.a.then", "week.other", "floor.a", "backups"]:
            with self.subTest(key=key):
                with self.assertRaises(settings.Refused):
                    self.put(key, "1")
        self.assertEqual(self.read(), BASE)

    def test_history_has_old_and_new(self):
        self.put("floor.a.pace", "fast")
        text = history.days("building", state=self.state)[0]["entries"][0]["text"]
        self.assertIn("floor.a.pace", text)
        self.assertIn("manual", text)
        self.assertIn("fast", text)

    def test_no_history_when_refused_or_unchanged(self):
        with self.assertRaises(settings.Refused):
            self.put("floor.a.pace", "warp")
        self.put("floor.a.pace", "manual")
        self.assertEqual(history.days("building", state=self.state), [])

    def test_ignore_until_the_weekly_reset(self):
        self.put("week.ignore", "on", now=1000, reset=5000)
        self.assertEqual(self.read()["week"]["ignore"], 5000)

    def test_ignore_needs_a_known_reset(self):
        with self.assertRaises(settings.Refused):
            self.put("week.ignore", "on", reset=None)
        self.assertIs(self.read()["week"]["ignore"], False)

    def test_ignore_clears_itself_after_the_reset(self):
        self.put("week.ignore", "on", now=1000, reset=5000)
        self.assertEqual(settings.view(self.read(), {}, 4999)["week"]["ignore"], 5000)
        self.assertIs(settings.view(self.read(), {}, 5000)["week"]["ignore"], False)
        self.assertTrue(settings.expire(self.path, 5001, self.state))
        self.assertIs(self.read()["week"]["ignore"], False)
        self.assertFalse(settings.expire(self.path, 5002, self.state))

    def test_ignore_off(self):
        self.put("week.ignore", "on")
        self.put("week.ignore", "off")
        self.assertIs(self.read()["week"]["ignore"], False)

    def test_budget_honours_a_timed_ignore(self):
        limits = {"seven_day": {"used_percentage": 99, "resets_at": 5000 + 86400}}
        config = json.loads(json.dumps(BASE))
        config["floors"]["a"]["pace"] = "manual"
        config["week"]["ignore"] = 100 + 86400 * 2
        go, why = budget.decide("a", config, limits, {}, 100 + 3600)
        self.assertIn("ignored", why)
        config["week"]["ignore"] = 50
        go, why = budget.decide("a", config, limits, {}, 100 + 3600)
        self.assertNotIn("ignored", why)

    def test_view_lists_floors_and_limits(self):
        v = settings.view(BASE, {"five_hour": {"used_percentage": 20}, "seven_day": {"used_percentage": 40, "resets_at": 9000}}, 1000)
        self.assertEqual(v["floors"][0], {"id": "a", "pace": "manual", "weight": 1})
        self.assertEqual(v["paces"], ["off", "manual", "fast"])
        self.assertEqual((v["five"], v["week_used"], v["reset"]), (20, 40, 9000))
        self.assertEqual((v["week"]["max"], v["week"]["head_start"]), (95, 10))

    def test_shuffle_desks_is_off_by_default_and_toggles(self):
        self.assertIs(settings.view(BASE, {}, 1000)["shuffle"], False)
        self.assertTrue(self.put("desks.shuffle", "on"))
        self.assertEqual(self.read()["desks"], {"shuffle": True})
        self.assertIs(settings.view(self.read(), {}, 1000)["shuffle"], True)
        self.assertFalse(self.put("desks.shuffle", "on"))
        self.assertTrue(self.put("desks.shuffle", "off"))
        self.assertEqual(self.read()["desks"], {"shuffle": False})
        with self.assertRaises(settings.Refused):
            self.put("desks.shuffle", "maybe")


if __name__ == "__main__":
    unittest.main()
