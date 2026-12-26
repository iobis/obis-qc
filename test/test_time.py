import os
import time as system_time
import unittest
from unittest.mock import patch
from obisqc import time
from obisqc.util.flags import Flag
from obisqc.model import Record


class TestTime(unittest.TestCase):

    def test_time_parsing(self):
        records = [
            Record(eventDate="1970-01-01T00:00:00"),
            Record(eventDate="1971-01-01T00:00:00"),
            Record(eventDate="1970-01-01T00:00:00/1971-01-01T00:00:00")
        ]
        time.check(records)
        self.assertEqual(records[0].get_interpreted("date_start"), 0)
        self.assertEqual(records[0].get_interpreted("date_mid"), 0)
        self.assertEqual(records[0].get_interpreted("date_end"), 0)
        self.assertEqual(records[0].get_interpreted("date_year"), 1970)
        self.assertEqual(records[1].get_interpreted("date_start"), 31536000000)
        self.assertEqual(records[1].get_interpreted("date_mid"), 31536000000)
        self.assertEqual(records[1].get_interpreted("date_end"), 31536000000)
        self.assertEqual(records[1].get_interpreted("date_year"), 1971)
        self.assertEqual(records[2].get_interpreted("date_start"), 0)
        #self.assertEqual(results[2]["annotations"]["date_mid"], 15768000000) # todo: fix
        self.assertEqual(records[2].get_interpreted("date_end"), 31536000000)

    @unittest.skipUnless(hasattr(system_time, "tzset"), "requires tzset")
    def test_midpoint_year_west_of_utc(self):
        record = Record(eventDate="2019-12-31/2020-01-02")
        try:
            with patch.dict(os.environ, TZ="EST5"):
                system_time.tzset()
                time.check_record(record)
        finally:
            system_time.tzset()
        self.assertEqual(record.get_interpreted("date_year"), 2020)

    def test_reversed_intervals(self):
        for value in (
            "2020/2019",
            "2020-03-01/02-29",
            "2019-05-20T15:00/14:59",
            "2019-05-20T15:00:01Z/2019-05-20T15:00:00Z",
            "2019-05-20T23:30-02:00/2019-05-21T01:00Z",
        ):
            with self.subTest(eventDate=value):
                record = Record(eventDate=value)
                time.check_record(record)
                self.assertTrue(record.is_invalid("eventDate"))
                for field in ("date_start", "date_mid", "date_end", "date_year"):
                    self.assertIsNone(record.get_interpreted(field))
                self.assertFalse(record.dropped)

    def test_ordered_intervals(self):
        for value in (
            "2020/2020",
            "2020-02-29/03-01",
            "2019-05-20T15:00/15:00",
            "2019-05-20T15:00:30/15:00",
            "2019-05-20T15:00+05:30/2019-05-20T10:00Z",
        ):
            with self.subTest(eventDate=value):
                record = Record(eventDate=value)
                time.check_record(record)
                self.assertFalse(record.is_invalid("eventDate"))
                self.assertIsNotNone(record.get_interpreted("date_start"))

    def test_min_date(self):
        records = [
            Record(eventDate="1870-01-01T00:00:00"),
        ]
        time.check(records, min_year=1900)
        self.assertTrue(records[0].get_interpreted("date_start") is None)
        self.assertTrue(records[0].get_interpreted("date_mid") is None)
        self.assertTrue(records[0].get_interpreted("date_end") is None)
        self.assertIn(Flag.DATE_BEFORE_MIN, records[0].flags)
        self.assertTrue(records[0].is_invalid("eventDate"))
        self.assertFalse(records[0].dropped)

        records = [
            Record(eventDate="0001-04-11"),
        ]
        time.check(records, min_year=1000)
        self.assertTrue(records[0].get_interpreted("date_start") is None)
        self.assertTrue(records[0].get_interpreted("date_mid") is None)
        self.assertTrue(records[0].get_interpreted("date_end") is None)
        self.assertIn(Flag.DATE_BEFORE_MIN, records[0].flags)
        self.assertTrue(records[0].is_invalid("eventDate"))
        self.assertFalse(records[0].dropped)

        records = [
            Record(eventDate="1590-04-11"),
        ]
        time.check(records)
        self.assertTrue(records[0].get_interpreted("date_start") is not None)
        self.assertTrue(records[0].get_interpreted("date_mid") is not None)
        self.assertTrue(records[0].get_interpreted("date_end") is not None)
        self.assertNotIn(Flag.DATE_BEFORE_MIN, records[0].flags)
        self.assertFalse(records[0].is_invalid("eventDate"))
        self.assertFalse(records[0].dropped)

    def test_future_date(self):
        records = [
            Record(eventDate="2300-01-01T00:00:00"),
            Record(eventDate="2006-01-29T11:49:00/2188-09-15T00:50:59")
        ]
        time.check(records)
        self.assertTrue(records[0].get_interpreted("date_start") is None)
        self.assertTrue(records[0].get_interpreted("date_mid") is None)
        self.assertTrue(records[0].get_interpreted("date_end") is None)
        self.assertIn(Flag.DATE_IN_FUTURE, records[0].flags)
        self.assertTrue(records[0].is_invalid("eventDate"))
        self.assertFalse(records[0].dropped)
        self.assertTrue(records[1].get_interpreted("date_start") is None)
        self.assertTrue(records[1].get_interpreted("date_mid") is None)
        self.assertTrue(records[1].get_interpreted("date_end") is None)
        self.assertIn(Flag.DATE_IN_FUTURE, records[1].flags)
        self.assertTrue(records[1].is_invalid("eventDate"))
        self.assertFalse(records[1].dropped)

    def test_year(self):
        records = [
            Record(eventDate="2010"),
            Record(eventDate="2010-01-01/2012-01-01")
        ]
        time.check(records, min_year=1900)
        self.assertEqual(records[0].get_interpreted("date_year"), 2010)
        self.assertEqual(records[1].get_interpreted("date_year"), 2011)

    def test_invalid_date_format(self):
        records = [
            Record(eventDate="12 January 1928"),
            Record(eventDate="7/23/19"),
        ]
        time.check(records)
        self.assertTrue(records[0].is_invalid("eventDate"))
        self.assertFalse(records[0].dropped)
        self.assertTrue(records[1].is_invalid("eventDate"))
        self.assertFalse(records[1].dropped)

    def test_missing_date(self):
        records = [
            Record()
        ]
        time.check(records)
        self.assertTrue(records[0].is_missing("eventDate"))
        self.assertFalse(records[0].dropped)

    # def test_bc_dates(self):
    #     records = [
    #         Record(eventDate="0000"),
    #         Record(eventDate="-0001-02-03")
    #     ]
    #     time.check(records)
    #     self.assertEqual(records[0].get_interpreted("date_year"), 0)
    #     self.assertEqual(records[1].get_interpreted("date_year"), -1)


if __name__ == "__main__":
    unittest.main()
