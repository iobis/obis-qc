from obisqc import absence
from obisqc import fields
from obisqc import location
from obisqc import taxonomy
from obisqc import time
from obisqc.model import Record
from obisqc.util.timing import Timings, measure
from typing import List, Optional


def check(records: List[Record], xylookup: bool = False, timings: Optional[Timings] = None):
    """Run all QC checks on records.

    Pass a Timings object to accumulate time spent per stage; reuse the same object
    across batches to get totals for a whole dataset.
    """
    with measure(timings, "whitespace"):
        for record in records:
            record.trim_whitespace()
    with measure(timings, "absence"):
        absence.check(records)
    with measure(timings, "fields"):
        fields.check(records)
    with measure(timings, "time"):
        time.check(records, min_year=1582)
    taxonomy.check(records, timings=timings)
    location.check(records, xylookup=xylookup, timings=timings)
