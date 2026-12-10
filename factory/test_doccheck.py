import unittest

import doccheck

ROADMAP = """# Roadmap
Updated 2026-12-10

## Now: a thing you can try
- [A-1](tickets/A-1.md): the thing

## Next: another
- [A-2](tickets/A-2.md): it

## Future
| | You will be able to | Size |
"""


def ticket(name, status):
    return name + ".md", f"---\nid: {name}\ntitle: t\nstatus: {status}\n---\n"


class Drift(unittest.TestCase):
    def found(self, roadmap=ROADMAP, options="", one="doing", two="todo", more=()):
        return " / ".join(doccheck.problems(roadmap, options, [ticket("A-1", one), ticket("A-2", two), *more]))

    def test_a_page_in_step_has_nothing_to_say(self):
        self.assertEqual(self.found(), "")

    def test_a_page_without_a_date(self):
        self.assertIn("Updated", self.found(ROADMAP.replace("Updated 2026-12-10\n", "")))

    def test_now_finished(self):
        self.assertIn("Now is finished", self.found(one="done"))

    def test_now_without_a_ticket(self):
        self.assertIn("Now lists no ticket", self.found(ROADMAP.replace("- [A-1](tickets/A-1.md): the thing", "- the thing"), one="done"))

    def test_next_already_done(self):
        self.assertIn("Next lists A-2", self.found(two="done"))

    def test_a_link_to_a_ticket_that_is_not_there(self):
        self.assertIn("A-9", self.found(options="[A-9](tickets/A-9.md)"))

    def test_an_open_ticket_on_neither_page(self):
        self.assertIn("A-3", self.found(more=[ticket("A-3", "todo")]))
        self.assertEqual(self.found(options="A-3 later", more=[ticket("A-3", "todo")]), "")
        self.assertEqual(self.found(more=[ticket("A-3", "done")]), "")


if __name__ == "__main__":
    unittest.main()
