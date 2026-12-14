# QuoteTrace

**Turn supplier quotes into data your team can review and reuse.** QuoteTrace is an early prototype for teams that retype values from PDFs or reconcile quote totals by hand. We’re looking for teams interested in testing whether it can reduce that work in a real workflow.

## See the result

Start with the [seven-slide overview](presentation/QuoteTrace.pdf). For the side-by-side examples, download the [interactive presentation](presentation/QuoteTrace.html) and open it in a browser. The [sample Excel workbook](presentation/QuoteTrace-sample.xlsx) shows what a handoff to a spreadsheet could look like.

## How the pipeline works

```mermaid
flowchart TD
    A["1. Upload a quote PDF"] --> B["2. PyMuPDF reads each page"]
    B -->|Enough text| D["3. Python organises the fields"]
    B -->|Little or no text| C["Tesseract OCR reads the page image"]
    C --> D
    D --> E["4. Check the amounts and flag discrepancies"]
    E --> F["5. Export a JSON file"]
    E -.->|Optional, with consent| G["Gemini suggests checks for a reviewer"]
    G -.->|Include suggestions| F
    F -.-> H["Example use · Populate an Excel workbook"]
```

1. **Upload the file.** The app checks the PDF’s size, page count and password protection, then processes it in memory.
2. **Read each page.** PyMuPDF extracts embedded text. If a page contains fewer than 20 characters after removing whitespace, QuoteTrace tries Tesseract optical character recognition (OCR) to read the words in the page image.
3. **Organise the data.** Python rules use labels and page layout to find the supplier, quote ID, expiry date, subtotal, tax and total. They standardise dates and amounts and keep a reference to the source page.
4. **Check the result.** Python compares the printed total with subtotal plus tax. It flags missing or conflicting values and withholds totals it cannot verify. With your consent, the Gemini language model can also review up to three pages for unclear labels, inconsistent formatting or unusual payment instructions. Its suggestions leave the extracted amounts unchanged.
5. **Export the record.** The app creates a JSON file containing the fields, source references, checks and any AI suggestions. The [sample workbook](presentation/QuoteTrace-sample.xlsx) shows how those values can populate Excel columns.

In the demo, a fictional quote prints **NZ$150**, but its subtotal and tax add up to **NZ$115**. QuoteTrace keeps both figures visible and leaves the accepted total blank, so a reviewer can follow up with the supplier. [See the sample quote](eval/fixtures/discrepancy.pdf)

The prototype targets simple English-language NZD quotes. The invoice example shows where the current rules need work when shipping or other charges affect the total. Excel is a sample mapping. Make and n8n are possible integration options for a future pilot.

## Work with us

**Bring one document your team handles often.** A redacted or fictional example and a blank copy of your usual output are enough for a first discussion. Tell us which fields people retype, what they check by hand and where the results go.

Together, we’ll choose the fields to capture, agree on what needs human review and sketch the output in your format. If the sample looks useful, we can scope a pilot and compare the results with manual entry on fresh documents. We’ll measure field accuracy, how often a document needs review and how much staff time the workflow takes. The goal is to give your team enough evidence to decide whether to expand.

To start, reply to the person who shared this repository or [open a GitHub issue](https://github.com/xiexie0910/extract_pipeline/issues/new) with a brief description of the workflow. GitHub issues are public, so share client documents through a channel we agree on together.

---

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
