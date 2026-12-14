import unittest
from obisqc.util.timing import Timings, measure


class TestTiming(unittest.TestCase):

    def test_accumulates_across_calls(self):
        timings = Timings()
        timings.add("a", 1.0)
        timings.add("b", 3.0)
        timings.add("a", 1.0)
        self.assertEqual(timings.seconds, {"a": 2.0, "b": 3.0})
        self.assertEqual(timings.total, 5.0)

    def test_merge(self):
        first = Timings()
        first.add("a", 1.0)
        second = Timings()
        second.add("a", 2.0)
        second.add("b", 1.0)
        first.merge(second)
        self.assertEqual(first.seconds, {"a": 3.0, "b": 1.0})

    def test_measure(self):
        timings = Timings()
        with measure(timings, "stage"):
            pass
        self.assertIn("stage", timings.seconds)
        with measure(None, "stage"):
            pass

    def test_summary_lines_sorted_slowest_first(self):
        timings = Timings()
        timings.add("fast", 1.0)
        timings.add("slow", 3.0)
        lines = timings.summary_lines()
        self.assertTrue(lines[0].startswith("slow"))
        self.assertIn("75.0%", lines[0])
        self.assertIn("25.0%", lines[1])


if __name__ == "__main__":
    unittest.main()
