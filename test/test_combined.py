import os
import unittest
import logging
from obisqc.util.flags import Flag
from obisqc.model import Record
from obisqc import check
from obisqc.util.timing import Timings


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)-12s %(levelname)-8s %(message)s", datefmt="%H:%M:%S")
logging.getLogger("urllib3").setLevel(logging.INFO)
logging.getLogger("obisqc.util.aphia").setLevel(logging.INFO)


needs_xylookup = unittest.skipUnless(os.environ.get("XYLOOKUP_DATA"), "XYLOOKUP_DATA is not set")


class TestCombined(unittest.TestCase):

    @needs_xylookup
    def test(self):
        records = [
            Record(occurrenceStatus="absent", scientificName="Vinundu guellemei", decimalLongitude=7.3, decimalLatitude=50.3, eventDate="1970-01-01T00:00:00")
        ]
        check(records, xylookup=True)
        self.assertTrue(records[0].absence)
        self.assertTrue(records[0].dropped)
        self.assertIn(Flag.WORMS_ANNOTATION_RESOLVABLE, records[0].flags)
        self.assertIn(Flag.NOT_MARINE, records[0].flags)
        self.assertIn(Flag.ON_LAND, records[0].flags)
        self.assertTrue(records[0].get_interpreted("decimalLongitude") == 7.3)
        self.assertTrue(records[0].get_interpreted("decimalLatitude") == 50.3)

    @needs_xylookup
    def test_timings(self):
        records = [
            Record(scientificName="Abra alba", decimalLongitude=2.8, decimalLatitude=51.3, eventDate="2021-01-01")
        ]
        timings = Timings()
        check(records, xylookup=True, timings=timings)
        check(records, xylookup=True, timings=timings)
        for stage in ["time", "taxonomy: name parsing (gnparser)", "taxonomy: name matching (sqlite)", "location: xylookup"]:
            self.assertIn(stage, timings.seconds)


if __name__ == "__main__":
    unittest.main()
