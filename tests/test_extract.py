import unittest
from pathlib import Path

import pymupdf

from extract import extract

FIXTURES = Path(__file__).resolve().parents[1] / "eval" / "fixtures"
HEADER = "Supplier: Pine Studio\nQuote ID: A-42\nValid until: 2027-04-02\n"


def pdf(*pages):
    with pymupdf.open() as doc:
        for text in pages:
            doc.new_page().insert_text((50, 50), text)
        return doc.tobytes()


class Totals(unittest.TestCase):
    def test_existing_inline(self):
        r = extract(pdf(HEADER + "Subtotal: NZD 1,000.90\nGST: $150.14\nTotal: 1151.04"))
        self.assertEqual(r["fields"]["total"], "1151.04")
        self.assertEqual(r["flags"], [])

    def test_split_cells(self):
        r = extract((FIXTURES / "balanced.pdf").read_bytes())
        self.assertEqual(r["fields"]["total"], "115.00")
        self.assertEqual(r["observed_total"]["page"], 1)
        self.assertEqual(r["flags"], [])

    def test_never_replace_printed_value(self):
        r = extract((FIXTURES / "discrepancy.pdf").read_bytes())
        self.assertEqual(r["computed_total"], "115.00")
        self.assertEqual(r["observed_total"]["value"], "150.00")
        self.assertEqual(r["observed_total"]["page"], 1)
        self.assertEqual(r["observed_total"]["excerpt"], "Total\n150.00")
        self.assertIsNone(r["fields"]["total"])
        self.assertEqual([f["code"] for f in r["flags"]], ["total_mismatch"])
