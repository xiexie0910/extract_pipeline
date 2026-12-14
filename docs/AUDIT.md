# Rebuild audit · 2026-12-14

## Reproduction

Open [the mismatch PDF](../eval/fixtures/discrepancy.pdf) or select the first sample. The first implementation, built here from the brief with inline fields only, read supplier, quote ID and validity date. [The captured baseline](inline-baseline.json) shows null for all three money values and three invalid-format flags. PyMuPDF returned the following text despite the visual alignment of the two columns.

```text
Subtotal
100.00
Tax
15.00
Total
150.00
```

An inline matcher saw a label with an empty value. Both new tests failed while the inline control passed. The two-cell rule in extract._rows now recognises this block and keeps the original excerpt. The PDFs differ in extracted text only at the printed total.

## Specification review

| Check | Measured result |
| --- | --- |
| python -m unittest -v | 29 passed, including real Tesseract and mocked provider HTTP |
| python benchmark.py | 4/4 contracts passed. Printed 4/4, computed 4/4, accepted 3, withheld 1 |
| Matched pair | Page 1 shows 115.00 or 150.00. Both compute 115.00. Only 115.00 is accepted |
| Separate two-page check | Page 2 shows 1,419.79. Accepted 1419.79 |
| Replacement InvoiceBenchmark pins | 0/6 printed matches, 0/6 computed matches, 6 accepted totals withheld. These EUR and adjusted layouts are outside the supported rule |
| InvoiceParser Pro | 2/4 printed matches on shipping and discount examples. All 4 accepted totals withheld. The dual-currency and inflated totals were unread |
| FATURA | Labelled subtotal present in OCR on 3/3 layouts. This measures recognition only |
| Payment rules, fictional test group | 3/3 cent matches, 0 withheld, 0 false alarms on 2 controls, 0 missed issues on 1 bypass case. Two cited lines await human scoring |
| Chromium at 1366 and 390 pixels | Upload, local check, citation, consent cancellation, mock review, JSON download and reset passed |

## Standards review

- tests/test_safety.py covers malformed money, absent totals, conflicting pages and unsafe cross-row joins. Blank or unsupported input stays visible for review.
- tests/test_app.py checks provider failures, consent, page scope, wrong-page evidence and attempted extra fields. The application never merges advice into local fields.
- The printed value and the accepted value have distinct JSON paths. The model selects a category with a source. Python chooses the corresponding action.
- The benchmark records file, manifest and implementation hashes. The small fictional test is a regression check and does not establish general payment-detection accuracy.

The original v3 checkout was missing. No historical compatibility or identical public pins are claimed. No live Gemini credentials were available. A human has yet to score citation relevance. DocILE requires an access request for research purposes and was left out.
