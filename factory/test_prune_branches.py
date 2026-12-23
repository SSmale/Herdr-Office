import unittest

import prune_branches as p


class Prune(unittest.TestCase):
    def test_only_a_merged_unchanged_free_branch_goes(self):
        merged = {"a": "1", "b": "1", "c": "1", "main": "1", "d": "1"}
        tips = {"a": "1", "b": "2", "c": "1", "main": "1"}  # b grew after its merge; d has no remote or local tip known
        self.assertEqual(p.candidates({"a", "b", "c", "main", "d", "e"}, merged, tips, busy={"c"}), ["a"])
