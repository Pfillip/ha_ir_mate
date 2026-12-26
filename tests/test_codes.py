"""Run with: python -m unittest discover tests"""

import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "codes", Path(__file__).parents[1] / "custom_components" / "ir_mate" / "codes.py"
)
codes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codes)

# Recorded event of an IR Mate (NEC).
EVENT = "8999,-4484,585,-545,582,-547,582,-545,585,-1674,584,-544,583,-545,583,-546,582,-547,581,-1675,582,-1676,583,-1674,584,-545,583,-1674,583,-1675,582,-546,583,-1674,584,-546,582,-546,582,-546,583,-545,582,-547,582,-547,582,-545,582,-546,583,-1675,582,-1674,584,-1673,584,-1673,583,-1674,584,-1673,583,-1673,583,-1675,582,-10000,"

# Another key of the same remote, as sent through the action.
SENT = [9046,-4485,588,-545,587,-574,558,-545,589,-1675,585,-548,585,-547,587,-546,586,-574,559,-1675,589,-1675,586,-1675,584,-546,584,-1677,584,-1674,583,-547,584,-1675,584,-545,585,-1673,586,-546,583,-545,584,-548,579,-550,584,-546,583,-545,585,-1675,584,-546,585,-1674,582,-1677,585,-1674,584,-1674,584,-1675,585,-1673,585]


class CodesTest(unittest.TestCase):
    def test_parse(self):
        code = codes.parse_raw(EVENT)
        self.assertEqual(len(code), 67)
        self.assertEqual(code[-1], 582)
        self.assertEqual(codes.parse_raw("abc"), [])
        self.assertEqual(codes.parse_raw(None), [])

    def test_parse_edited(self):
        self.assertEqual(codes.parse_edited("9000, -4500,\n560"), [9000, -4500, 560])
        self.assertEqual(codes.parse_edited("- 9000\n- -4500\n- 560"), [9000, -4500, 560])
        self.assertEqual(codes.parse_edited("[9000,-4500,560,-10000]"), [9000, -4500, 560])
        for bad in ("", "abc", "9000, x", "-560, 9000", "9000, 0, 560", "1.5"):
            self.assertEqual(codes.parse_edited(bad), [], bad)

    def test_match_with_jitter(self):
        code = codes.parse_raw(EVENT)
        jittered = [v + (60 if v > 0 else -60) for v in code]
        self.assertTrue(codes.matches(code, jittered))

    def test_different_keys_do_not_match(self):
        self.assertFalse(codes.matches(codes.parse_raw(EVENT), SENT))

    def test_single_bit_differs(self):
        code = list(SENT)
        code[3] = -1675
        self.assertFalse(codes.matches(SENT, code))

    def test_repeated(self):
        self.assertEqual(codes.repeated([1, -2, 3], 2), [1, -2, 3, -40000, 1, -2, 3])


if __name__ == "__main__":
    unittest.main()
