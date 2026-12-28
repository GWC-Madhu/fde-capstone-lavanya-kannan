"""Run from the project folder: python -m unittest discover tests"""

import contextlib
import io
import json
import logging
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from cleaner import DataCleaner, load_rules  # noqa: E402

CUSTOMER_RULES = load_rules(PROJECT / "rules" / "customers.json")


class CleanerTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(logging.basicConfig, force=True, handlers=[logging.NullHandler()])
        self.folder = Path(folder.name)

    def clean(self, source, rules=None):
        """Clean a file (or raw bytes) and return the records, terminal text and log text."""
        if isinstance(source, bytes):
            path = self.folder / "data.csv"
            path.write_bytes(source)
            source = path
        output, log = self.folder / "out.json", self.folder / "run.log"
        terminal = io.StringIO()
        with contextlib.redirect_stdout(terminal):
            cleaner = DataCleaner(source, output, log, rules)
            cleaner.save_json(cleaner.clean_file())
        self.failed = cleaner.file_failed
        return json.loads(output.read_text("utf-8")), terminal.getvalue(), log.read_text("utf-8")

    def test_customers(self):
        records, _, _ = self.clean(PROJECT / "input/customers.csv", CUSTOMER_RULES)
        self.assertEqual([r["customer_id"] for r in records], [101, 102, 105])

    def test_other_columns_and_separator_without_rules(self):
        records, terminal, _ = self.clean(PROJECT / "input/products.csv")
        self.assertEqual([r["sku"] for r in records], ["A-001", "A-002", "A-004", "A-006"])
        self.assertEqual(records[0]["price"], 24.5)
        self.assertIn("Line 4 rejected: price is not a number: 'abc'", terminal)
        self.assertIn("Line 6 rejected: product is empty", terminal)

    def test_errors_are_in_terminal_and_log(self):
        _, terminal, log = self.clean(PROJECT / "input/customers.csv", CUSTOMER_RULES)
        for message in ("Line 4 rejected: name is empty", "Line 5 rejected: email is not a valid email"):
            self.assertIn(message, terminal)
            self.assertIn(message, log)

    def test_three_bad_files(self):
        expected = {
            "missing_values.csv": "name is empty",
            "invalid_types.csv": "age is not a number: 'twenty'",
            "missing_columns.csv": "Missing required columns: age",
        }
        for name, message in expected.items():
            with self.subTest(name):
                records, terminal, _ = self.clean(PROJECT / "input/bad_inputs" / name, CUSTOMER_RULES)
                self.assertEqual(records, [])
                self.assertIn(message, terminal)

    def test_empty_file_is_reported(self):
        records, terminal, _ = self.clean(b"")
        self.assertEqual(records, [])
        self.assertTrue(self.failed)
        self.assertIn("The CSV file is empty", terminal)

    def test_row_with_too_many_values(self):
        records, terminal, _ = self.clean(b"a,b\n1,2\n3,4,5\n")
        self.assertEqual(records, [{"a": 1, "b": 2}])
        self.assertIn("Line 3 rejected: has 3 values, but the file has 2 columns", terminal)

    def test_mostly_blank_column_is_optional(self):
        records, _, _ = self.clean(b"id,note\n1,\n2,\n3,hello\n")
        self.assertEqual(records[0], {"id": 1, "note": None})
        self.assertEqual(len(records), 3)

    def test_codes_keep_leading_zeros(self):
        records, _, _ = self.clean(b"pin,city\n007,Chennai\n012,Salem\n")
        self.assertEqual(records[0]["pin"], "007")

    def test_blank_and_repeated_column_names(self):
        records, _, _ = self.clean(b",x,x\n1,2,3\n")
        self.assertEqual(records, [{"column_1": 1, "x": 2, "x_2": 3}])

    def test_line_break_inside_a_quoted_value(self):
        records, _, _ = self.clean(b'id,address\r\n1,"12 Main St\r\nChennai"\r\n2,Salem\r\n')
        self.assertEqual(len(records), 2)
        self.assertIn("Chennai", records[0]["address"])

    def test_excel_encodings(self):
        for encoding in ("utf-8-sig", "cp1252", "utf-16"):
            with self.subTest(encoding):
                records, _, _ = self.clean("name,age\nRené,30\n".encode(encoding))
                self.assertEqual(records, [{"name": "René", "age": 30}])


if __name__ == "__main__":
    unittest.main()
