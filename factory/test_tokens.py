import json
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tokens  # noqa: E402

TODAY = date(2026, 12, 29)
STAMP = datetime(2026, 12, 29, 12, 0).astimezone().isoformat()


def line(mid, i, c, o, k=0, rid=None):
    return json.dumps({"timestamp": STAMP, "requestId": rid or "r" + mid, "message": {
        "id": mid, "model": "claude-sonnet", "usage": {"input_tokens": i, "cache_read_input_tokens": c,
                                                       "output_tokens": o, "cache_creation_input_tokens": k}}})


class AgentRows(unittest.TestCase):
    def rows(self, lines):
        return tokens.agent_row("dev", list(tokens.usages(lines, TODAY).values()))

    def test_exact_numbers(self):
        row = self.rows([line("a", 10, 1000, 20, 100), line("b", 5, 3000, 5, 0)])
        self.assertEqual(row, {"role": "dev", "turns": 2, "max_context": 3005, "mean_context": 2057,
                               "cached": 4000, "fresh": 40, "ratio": 100.0})

    def test_a_reply_logged_three_times_counts_once(self):
        self.assertEqual(self.rows([line("a", 10, 1000, 20)] * 3)["turns"], 1)

    def test_no_turns_today_is_absent(self):
        self.assertIsNone(tokens.agent_row("dev", []))

    def test_worst_first(self):
        rows = [{"floor": "f", "role": "qa", "cached": 5}, {"floor": "f", "role": "dev", "cached": 9}]
        self.assertEqual([r["role"] for r in tokens.worst_first(rows)], ["dev", "qa"])


class Main(unittest.TestCase):
    def run_main(self, with_agents):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            (home / "my").mkdir()
            (home / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "f", "path": "/x"}]}))
            logs = home / "logs"
            for role, n in (("dev", 3), ("qa", 1)):
                f = logs / f"-x--claude-worktrees-factory-{role}"
                f.mkdir(parents=True)
                (f / "s.jsonl").write_text("\n".join(line(f"{role}{k}", 1, 100 * (k + 1), 1) for k in range(n)))
            out = home / "tokens.json"
            with mock.patch.object(tokens, "FACTORY", home), mock.patch.object(tokens, "OUT", out), \
                    mock.patch.object(tokens, "LOGS", logs), mock.patch.object(tokens, "date") as dt, \
                    mock.patch.object(sys, "argv", ["tokens.py"]):
                dt.today.return_value = TODAY
                tokens.main()
            return json.loads(out.read_text())

    def test_agents_listed_worst_first_and_floor_totals_hold(self):
        got = self.run_main(True)
        self.assertEqual([(a["role"], a["turns"], a["cached"]) for a in got["agents"]], [("dev", 3, 600), ("qa", 1, 100)])
        self.assertEqual(got["floors"], {"f": {"used": 8, "cached": 700, "opus": 0}})


if __name__ == "__main__":
    unittest.main()
