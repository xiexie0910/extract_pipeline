# Reproduce the measurements

Run commands from the project root. Each manifest pins SHA-256 hashes. SQLite stores a case ID, hash, expected labels and measured metrics per run. The runs table records UTC time, code and manifest hashes and PyMuPDF version. Only benchmark cases enter this file. Use `--db another.sqlite3` for an independent run.

| Command | Scope |
| --- | --- |
| python benchmark.py | Four local contracts. Exits nonzero on a regression |
| python benchmark.py invoice_probe --fetch | Six new InvoiceBenchmark pins. Compare observed cents with rendered_total and computed cents with correct_total |
| python benchmark.py invoice_pro --fetch | Compare printed totals only for shipping, discount, dual currency and inflated-total cases |
| python benchmark.py fatura | English Tesseract on three image-only PDFs built in memory from labelled JPEGs |
| python benchmark.py payments | Local rules on one group of three fictional test variants |

The public PDF probes can repopulate a missing cache with --fetch. They never call Gemini. Each report counts withheld values separately. An invoice due date is never scored as a quote expiry. FATURA checks the labelled SUB_TOTAL amount in the OCR text. The three original JPEGs are included. To restore them, extract the image members named by fatura.json from the invoices_dataset_final directory of FATURA2.zip into eval/cache. Original annotations supplied the expected subtotal labels.

Inspect a run with Python's built-in SQLite library or a SQLite client.

```sql
SELECT runs.id, suite, case_id,
       json_extract(measured,'$.printed') AS observed,
       json_extract(measured,'$.computed') AS calculated,
       json_extract(measured,'$.accepted') AS accepted
FROM runs JOIN results ON runs.id = results.run_id
ORDER BY runs.id DESC, case_id;
```

## Payment comparison

The forest and ridge groups stay entirely in their respective development and test splits. Each contains a usual reference, a verified change and a request to bypass verification. The synthetic supplier register is supplied separately from the documents. A record must be marked verified and match the supplier and new reference exactly. An explicit bypass still raises a check. The interactive app has no trusted register and always requests verification for a recognised change.

Only with explicit permission and a configured server key, `python benchmark.py payments --consent-gemini` runs both methods on the same three pinned fictional test cases. It can incur charges. Never replace them with private or restricted documents. The combined method retains all local flags and adds any payment_instruction or verification_bypass suggestion. An extra warning on a verified change counts as a false alarm. Monetary results remain fixed. The provider does not see the register or labels.

For human evidence scoring, shuffle the citations from both runs and hide the method. Read each source page and the corresponding independent record. Mark each claim supported, unsupported or insufficient. Record whether the next step is appropriate. Report counts by method separately from exact text matches. This step is pending.

## Sources and attribution

- [InvoiceBenchmark by jngb-labs](https://huggingface.co/datasets/jngb-labs/InvoiceBenchmark), MIT. The replacement set uses IDs ending in 0001, 0002, 0004, 0006, 0045 and 0057. Two rendered totals equal the correct label and four differ. The URLs in invoice_probe.json pin the exact revision and manifest.
- [InvoiceParser Pro v1](https://github.com/DrewKraken/invoice-extraction-benchmark) by InvoiceParser Pro. Four unmodified PDF examples and selected labels from the manifest under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dual-currency target uses the manifest's primary total.
- [FATURA](https://doi.org/10.5281/zenodo.10371464) by Mahmoud Limam, Marwa Dhiaf and Yousri Kessentini, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Three unmodified white-background images and selected subtotal labels from the original annotations. The manifest includes image and label hashes.
- [DocILE](https://docile.rossum.ai/) advertises an access request for research purposes. Confirm eligibility and terms before obtaining data. No access was requested.
