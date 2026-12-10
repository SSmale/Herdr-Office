import unittest

import board

ROADMAP = """# Roadmap

## Now: find a milk machine near you
Try it: open the site and type a postcode
Not in it: MV-003 reviews
- [MV-001](tickets/MV-001.md) search
- [MV-002](tickets/MV-002.md) map
- [MV-010](tickets/MV-010.md) results

## Next: save favourites
- [MV-004](tickets/MV-004.md)
"""


def items(**status):
    return [{"id": f"MV-{k[1:]}", "title": "t", "status": v} for k, v in status.items()]


class Increment(unittest.TestCase):
    def test_counts_the_done_tickets_listed_under_now(self):
        got = board.increment(ROADMAP, items(m001="done", m002="doing", m010="merged", m003="done", m004="done"))
        self.assertEqual(got, {"goal": "find a milk machine near you", "done": 2, "total": 3})

    def test_a_dropped_ticket_is_not_counted(self):
        self.assertEqual(board.increment(ROADMAP, items(m001="done", m002="dropped"))["total"], 1)

    def test_a_roadmap_without_now_has_no_increment(self):
        self.assertIsNone(board.increment("# Roadmap\n\n## 1. Clear the queue\n- MV-001\n", items(m001="done")))


if __name__ == "__main__":
    unittest.main()
