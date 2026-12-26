import sqlite3
import unittest
from unittest.mock import patch

from obisqc.util import aphia


@unittest.skipUnless(hasattr(sqlite3.Connection, "setlimit"), "requires SQLite limit support")
class TestAphiaBatches(unittest.TestCase):
    def setUp(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute(
            "CREATE TABLE parsed (aphiaid INTEGER, canonical TEXT, authorship TEXT, "
            "valid_aphiaid INTEGER, record TEXT, bold_id TEXT, ncbi_id TEXT)"
        )
        con.executemany(
            "INSERT INTO parsed VALUES (?, ?, ?, ?, ?, NULL, NULL)",
            [
                (1, "First", "A", 1, '{"AphiaID": 1}'),
                (2, "First", "B", 1, '{"AphiaID": 2}'),
                (3, "Second", "C", 3, '{"AphiaID": 3}'),
            ],
        )
        con.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER, 2)
        connect = patch.object(aphia.sqlite3, "connect", return_value=con)
        self.connect = connect.start()
        self.addCleanup(connect.stop)

    def test_no_keys(self):
        self.assertEqual(aphia.match_parsed_names([(None, None)]), [[]])
        self.assertEqual(aphia.fetch_aphia_batch([None]), {})
        self.connect.assert_not_called()

    def test_match_names(self):
        names = [("First", "B"), ("Missing", None), ("Second", None), ("First", "A"), (None, None)]
        matches = aphia.match_parsed_names(names)
        self.assertEqual([[row["aphiaid"] for row in rows] for rows in matches], [[2], [], [3], [1], []])

    def test_fetch_ids(self):
        results = aphia.fetch_aphia_batch([3, 1, 2, 3, 4, None, 5])
        self.assertEqual(set(results), {1, 2, 3, 4, 5})
        for key in (1, 2, 3):
            self.assertEqual(results[key]["record"], {"AphiaID": key})
        for key in (4, 5):
            self.assertEqual(results[key], {"record": None})
