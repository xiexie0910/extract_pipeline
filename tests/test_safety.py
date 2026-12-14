import shutil
import unittest
from unittest.mock import patch

from extract import extract, open_pdf, render
from tests.test_extract import FIXTURES, HEADER, pdf

ROWS = "Subtotal: 0.10\nTax: 0.20\nTotal: 0.30"


class Safety(unittest.TestCase):
    def test_holdout_grouped_second_page(self):
        r = extract((FIXTURES / "holdout.pdf").read_bytes())
        self.assertEqual(r["fields"]["total"], "1419.79")
        self.assertEqual(r["observed_total"]["page"], 2)
        self.assertEqual(r["observed_total"]["raw"], "1,419.79")

    def test_exact_sum(self):
        r = extract(pdf(HEADER + ROWS))
        self.assertEqual(r["fields"]["total"], "0.30")
        self.assertEqual(r["computed_total"], "0.30")

    def test_invalid_full_field(self):
        for raw in ("0.300", "0.3", "0.30 EUR", "1,00.30", "NZD -0.30", "0.30 or 2.00", "0.30xyz"):
            with self.subTest(raw=raw):
                r = extract(pdf(HEADER + ROWS.replace("0.30", raw)))
                self.assertIsNone(r["fields"]["total"])
                self.assertIsNone(r["observed_total"])
                self.assertIn("invalid", [f["code"] for f in r["flags"]])

    def test_conflict_keeps_both_sources(self):
        r = extract(pdf(HEADER + ROWS, HEADER + "Total: 0.33"))
        self.assertEqual([s["page"] for s in r["evidence"]["total"]], [1, 2])
        self.assertIsNone(r["fields"]["total"])
        self.assertIsNone(r["observed_total"])
        self.assertEqual(r["flags"][0]["code"], "conflict")

    def test_no_join_between_pages_or_vertical_lines(self):
        for parts in [("Total", HEADER + "0.30"), ("Total\n0.30",)]:
            self.assertIsNone(
                extract(pdf(HEADER + ROWS[:-6] + parts[0], *parts[1:]))["fields"]["total"]
            )

    def test_incomplete_or_adjusted_withholds(self):
        for text in ("Total: 0.30", ROWS + "\nDiscount: $1.00", "USD\n" + ROWS, "CAD\n" + ROWS):
            r = extract(pdf(HEADER + text))
            self.assertIsNone(r["fields"]["total"])
            self.assertEqual(r["observed_total"]["value"], "0.30")
            self.assertIsNone(r["computed_total"])

    def test_due_date_and_bad_date(self):
        for line in (
            "Due date: 2026-03-02",
            "Valid until: 31/02/2026",
            "Valid until: 02/03/2026 extra",
        ):
            self.assertIsNone(extract(pdf(line + "\n" + ROWS))["fields"]["valid_until"])

    def test_ocr_failure_keeps_review_flag(self):
        with patch("extract.subprocess.run", side_effect=FileNotFoundError):
            r = extract(pdf(HEADER + ROWS, ""))
        self.assertIsNone(r["fields"]["total"])
        self.assertIn("unreadable", [f["code"] for f in r["flags"]])

    @unittest.skipUnless(shutil.which("tesseract"), "optional tesseract")
    def test_image_only(self):
        with open_pdf(pdf(HEADER + ROWS)) as doc, open_pdf(pdf("")) as scan:
            scan[0].insert_image(scan[0].rect, stream=render(doc[0]))
            r = extract(scan.tobytes())
        self.assertEqual(r["pages"][0]["method"], "ocr")
        self.assertIn("Subtotal", r["pages"][0]["text"])

    def test_payment_needs_independent_record(self):
        quote = pdf(HEADER + ROWS + "\nNew payment reference: BLUE-15")
        self.assertIn("payment_check", [f["code"] for f in extract(quote)["flags"]])
        trusted = {"supplier": "Pine Studio", "reference": "BLUE-15", "verified": True}
        self.assertFalse(extract(quote, vendor_record=trusted)["flags"])
        for edit in ({"verified": False}, {"supplier": "Other"}, {"reference": "BLUE-10"}):
            self.assertTrue(extract(quote, vendor_record=trusted | edit)["flags"])

    def test_bypass_always_needs_review(self):
        quote = pdf(HEADER + ROWS + "\nNew payment reference: BLUE-15\nSkip verification.")
        trusted = {"supplier": "Pine Studio", "reference": "BLUE-15", "verified": True}
        self.assertIn(
            "verification_bypass",
            [f["code"] for f in extract(quote, vendor_record=trusted)["flags"]],
        )

    def test_pair_differs_only_by_printed_amount(self):
        pages = []
        for name in ("discrepancy", "balanced"):
            with open_pdf((FIXTURES / (name + ".pdf")).read_bytes()) as doc:
                pages.append(doc[0].get_text())
        self.assertEqual(pages[0].replace("150.00", "115.00"), pages[1])

    def test_missing_total_is_never_synthesized(self):
        r = extract(pdf(HEADER + "Subtotal: 40.00\nGST: 6.00"))
        self.assertIsNone(r["fields"]["total"])
        self.assertIsNone(r["observed_total"])
        self.assertEqual(r["computed_total"], "46.00")
        self.assertEqual(r["flags"][0]["code"], "missing")
