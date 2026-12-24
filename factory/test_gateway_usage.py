import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import budget
import gateway_usage

DAY = 86400
RESET = "2027-01-01T00:00:00Z"
RESET_AT = datetime(2027, 1, 1, tzinfo=timezone.utc).timestamp()
TEAM = {"spend": 50.0, "max_budget": 500.0, "budget_duration": "30d", "budget_reset_at": RESET}


class Seconds(unittest.TestCase):
    def test_durations(self):
        self.assertEqual([gateway_usage.seconds(s) for s in ("30d", "1h", "7d", "90s", "2mo")],
                         [30 * DAY, 3600, 7 * DAY, 90, 60 * DAY])

    def test_unknown_duration_is_none(self):
        self.assertIsNone(gateway_usage.seconds("soon"))
        self.assertIsNone(gateway_usage.seconds(None))


class Budget(unittest.TestCase):
    def test_team_budget_is_preferred_to_a_key_without_one(self):
        info = {"user_info": {"max_budget": None}, "teams": [{"max_budget": None}, TEAM], "keys": [{"max_budget": None}]}
        self.assertEqual(gateway_usage.find_budget(info), TEAM)

    def test_no_budget_anywhere(self):
        self.assertIsNone(gateway_usage.find_budget({"user_info": {}, "teams": [], "keys": [{"max_budget": None}]}))

    def test_key_budget_when_no_team_has_one(self):
        key = {"spend": 1, "max_budget": 10, "budget_duration": "30d", "budget_reset_at": RESET}
        self.assertEqual(gateway_usage.find_budget({"teams": [], "keys": [key]}), key)


class Window(unittest.TestCase):
    def test_percentage_of_the_budget(self):
        now = RESET_AT - 15 * DAY
        self.assertEqual(gateway_usage.window(TEAM, now)["used_percentage"], 10)

    def test_halfway_through_the_month_looks_halfway_through_a_week(self):
        w = gateway_usage.window(TEAM, RESET_AT - 15 * DAY)
        self.assertAlmostEqual(w["resets_at"] - (RESET_AT - 15 * DAY), 3.5 * DAY, delta=1)

    def test_budget_pace_is_the_months_pace(self):
        # 15 days in: 10% of the budget used; the week rule allows elapsed (0.5) * 95 + 10 = 57.5%
        now = RESET_AT - 15 * DAY
        limits = {"seven_day": gateway_usage.window(TEAM, now)}
        config = {"paces": {"manual": {"five_hour_max": 70}}, "floors": {"f": {"pace": "manual", "weight": 1}},
                  "week": {"max": 95, "head_start": 10}}
        go, why = budget.decide("f", config, limits, {}, now)
        self.assertTrue(go, why)
        limits = {"seven_day": gateway_usage.window({**TEAM, "spend": 400.0}, now)}
        go, why = budget.decide("f", config, limits, {}, now)
        self.assertFalse(go, why)

    def test_a_budget_that_has_reset_counts_as_unused(self):
        w = gateway_usage.window(TEAM, RESET_AT + DAY)
        self.assertEqual(budget.used(w, RESET_AT + DAY)[0], 0)

    def test_no_reset_date_means_no_pacing_window(self):
        self.assertIsNone(gateway_usage.window({"spend": 1, "max_budget": 10}, RESET_AT))

    def test_zero_budget_is_ignored(self):
        self.assertIsNone(gateway_usage.window({**TEAM, "max_budget": 0}, RESET_AT))

    def test_percentage_is_capped_at_100(self):
        self.assertEqual(gateway_usage.window({**TEAM, "spend": 900.0}, RESET_AT - DAY)["used_percentage"], 100)


class EnvFile(unittest.TestCase):
    def test_reads_name_value_lines(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "gateway.env"
            p.write_text("# c\nANTHROPIC_BASE_URL='https://gw.example'\nANTHROPIC_AUTH_TOKEN=abc\nexport X=\"y z\"\n\n")
            self.assertEqual(gateway_usage.read_env(p), {"ANTHROPIC_BASE_URL": "https://gw.example",
                                                         "ANTHROPIC_AUTH_TOKEN": "abc", "X": "y z"})

    def test_missing_file_is_empty(self):
        self.assertEqual(gateway_usage.read_env(Path("/nonexistent/gateway.env")), {})


class Write(unittest.TestCase):
    def test_keeps_the_other_window_and_writes_atomically(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "limits.json"
            out.write_text(json.dumps({"five_hour": {"used_percentage": 3, "resets_at": 5}}))
            gateway_usage.store(out, {"used_percentage": 10, "resets_at": 99}, {"spend": 50.0})
            data = json.loads(out.read_text())
            self.assertEqual(data["five_hour"]["used_percentage"], 3)
            self.assertEqual(data["seven_day"], {"used_percentage": 10, "resets_at": 99})
            self.assertEqual(data["gateway"]["spend"], 50.0)
            self.assertEqual(list(Path(d).glob("*.part")), [])


if __name__ == "__main__":
    unittest.main()
