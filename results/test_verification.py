"""Small offline regression tests for review selection and missing replay bounds."""

import unittest

from verify import change, edge, hits, matched


class VerificationTest(unittest.TestCase):
    def test_missing_outcomes(self):
        one = {"success": "1", "lift": "1"}
        zero = {"success": "0", "lift": "0"}
        self.assertEqual(change(None, None), (-1, 1, -1, 1))
        self.assertEqual(change(None, zero), (-1, 0, -1, 0))
        self.assertEqual(change(one, None), (-1, 0, -1, 0))
        self.assertEqual(change(None, one), (0, 1, 0, 1))
        self.assertEqual(change(zero, one), (1, 1, 1, 1))

    def test_geometry(self):
        row = dict(ax=0.14, ay=0.5, bx=0.6, by=0.5)
        self.assertFalse(edge(row))
        self.assertTrue(edge(dict(row, ax=0.13)))
        self.assertTrue(edge(dict(row, bx=0.90)))
        self.assertTrue(edge(dict(row, bx=0.25)))

    def test_ambiguous_box(self):
        row = dict(valid="1", ax=0.5, ay=0.5, tx=0.4375, ty=0.5, ox=0.5625, oy=0.5)
        self.assertFalse(hits(row, "a"))
        self.assertTrue(hits(dict(row, ax=0.4375), "a"))
        self.assertFalse(hits(dict(row, ax=0.4375, valid="0"), "a"))

    def test_hash_comparison(self):
        pair = dict(init_hash="a", obs_hash="b")
        self.assertTrue(matched(pair, pair))
        self.assertFalse(matched(pair, dict(pair, obs_hash="c")))
        empty = dict(init_hash="", obs_hash="")
        self.assertFalse(matched(empty, empty))


if __name__ == "__main__":
    unittest.main()
