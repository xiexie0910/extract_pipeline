# QuoteTrace

Review a supplier quote alongside its source PDF. Every recognised field carries a one-based page reference. Select the page badge to see its source and export JSON to inspect the decision.

## Run locally

Use Python 3.11+ in a virtual environment. The app has one Python runtime dependency. Install Tesseract with English data separately if you need scanned pages.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:3000. The first sample is a fictional [one-page quote](eval/fixtures/discrepancy.pdf). Use the filename menu for the [matching version](eval/fixtures/balanced.pdf), a two-page example or a plain inline quote. Upload or drop an unlocked PDF of up to 12 MiB and 20 pages.

| Input | Printed on page | Calculated | Accepted in JSON | Decision |
| --- | --- | --- | --- | --- |
| Tern Print Studio | 150.00 on 1 | 115.00 | null | Ask the supplier to confirm |
| Revised sample | 115.00 on 1 | 115.00 | 115.00 | Totals match |
| Wayfinding panels | 1,419.79 on 2 | 1419.79 | 1419.79 | Totals match |

## Boundaries

The synchronous Python server reads uploads in memory. It has no upload history or login. Keep it on a trusted machine. On a hosted preview, the server runs on that Cloud machine, so use fictional PDFs. The exported JSON contains document text.

Local extraction works without credentials. For optional live review, set the server environment variable `GEMINI_API_KEY` before startup. Override `GEMINI_MODEL` if needed. Each review requires separate consent. Use only permitted material. Keep client, employer and restricted data out of Gemini. Provider failures leave extraction and export available.

The parser targets simple English NZD-style quotes. A bare dollar sign or number relies on this assumption. Currency and adjustment keywords are conservative heuristics. The parser does not assess expiry relative to today, calculate tax rates or validate line items. Partial scans on text-heavy pages can be missed. An arithmetic match never approves payment.

## Verify

```sh
python -m unittest -v
python benchmark.py
python benchmark.py invoice_probe --fetch
python benchmark.py invoice_pro --fetch
python benchmark.py fatura
python benchmark.py payments
```

For the separate Chromium check, install Playwright and use a system Chromium or run `python -m playwright install chromium`. Then run `python browser_check.py`. Only the Gemini HTTP transport is mocked.

See the [feature map](docs/FEATURES.md), [evaluation guide](eval/README.md), [glossary](GLOSSARY.md) and [measured results](docs/AUDIT.md). This rebuild defines its own version 1 export. The original v3 files and pins were unavailable for comparison.

## Client presentation

Open [QuoteTrace.html](presentation/QuoteTrace.html) locally in a browser for the interactive demo. The [PDF](presentation/QuoteTrace.pdf) and [sample workbook](presentation/QuoteTrace-sample.xlsx) are ready to share. The examples use fictional data. See [benchmark credits](eval/README.md) for sources.
