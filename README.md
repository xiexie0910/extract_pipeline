# QuoteTrace

**How much time does your team spend copying supplier quotes into a spreadsheet and checking the totals?** We built QuoteTrace to see how much of that work a computer can handle and where a person still needs to step in.

The prototype reads a PDF, organises six fields and checks the arithmetic. Your team can trace each figure back to the source page and see which amounts need a second look.

[View the seven-slide overview](presentation/QuoteTrace.pdf) · [See the Excel example](presentation/QuoteTrace-sample.xlsx) · [Explore a pilot with us](#work-with-us)

## See a NZ$35 discrepancy from PDF to Excel

1. **Open the [sample quote](eval/fixtures/discrepancy.pdf).** The supplier lists NZ$100 for printing and NZ$15 in tax. The printed total is NZ$150.
2. **Check the result.** QuoteTrace calculates NZ$115 and flags the NZ$35 difference. A reviewer can check the original page and ask the supplier to confirm the amount.
3. **Look at row 6 in the [sample workbook](presentation/QuoteTrace-sample.xlsx).** You can see both figures side by side. The **Accepted** cell stays blank, so anyone using the spreadsheet can see that the amount needs review.

To compare the original documents with the app’s results, [download the interactive demo](https://github.com/xiexie0910/extract_pipeline/raw/refs/heads/main/presentation/QuoteTrace.html) and open it in a browser. Select either image on slides 2, 3 or 5 to enlarge it.

## How the pipeline works

```mermaid
flowchart TD
    A["Upload a supplier quote PDF"] --> B["PyMuPDF reads each page"]
    B -->|Text available| D["Python organises six fields"]
    B -->|Little or no text| C["Tesseract OCR reads the page image"]
    C --> D
    D --> E["Check totals and flag missing or conflicting values"]
    E --> F["Export a structured JSON file"]
    E -.->|Optional, with consent| G["Gemini suggests additional checks"]
    G -.-> F
    F -.-> H["Example use · Fill an Excel row"]
```

- **Read the document.** PyMuPDF reads text directly from the PDF. On pages with very little text, QuoteTrace tries optical character recognition (OCR) to read words and numbers from the image.
- **Organise and check the figures.** Python rules identify the supplier, quote ID, expiry date, subtotal, tax and total. They standardise dates and amounts, keep page references and compare the printed total with subtotal plus tax.
- **Review exceptions.** Select a page reference to check a value. With your consent, the Gemini language model can also flag unclear labels, inconsistent formatting or unusual payment instructions. Its suggestions leave the amounts unchanged.
- **Reuse the result.** The app exports a JSON file, a structured record other software can read. We used four exports to build the Excel example. A pilot could test adding rows to your tracker or routing flagged records to a reviewer through Make or n8n.

## What we’ve tested

The prototype currently supports simple English-language quotes in New Zealand dollars. In a small test, it read the printed total correctly on **all four fictional quotes**. Three totals matched the arithmetic. It flagged the fourth for the discrepancy shown above.

On ten public invoice examples, it read **two printed totals correctly** and withheld all ten from acceptance. Charges such as shipping and discounts need additional rules. These results help us choose what to test on your documents. [See the test results](docs/AUDIT.md)

## Work with us

**Which document would you like to stop retyping?** Start with one recurring task. Tell us roughly how many documents you handle, which fields you copy and where the information goes.

> “We receive about 80 quotes a month. We copy supplier names, expiry dates and totals into Excel. Checking revised quotes takes the most time.”

[Start a conversation on GitHub](https://github.com/xiexie0910/extract_pipeline/issues/new?title=Explore%20a%20document%20workflow&body=We%20process%20roughly%20___%20documents%20per%20month.%0AWe%20copy%20___%20from%20___%20into%20___.%0AThe%20step%20that%20takes%20the%20most%20time%20is%20___.%0AWe%20need%20a%20person%20to%20check%20___.%0A%0APlease%20keep%20this%20public%20description%20general%20and%20leave%20out%20attachments%20and%20confidential%20details.) or reply to the person who shared this project. GitHub issues are public. Keep the description general and arrange a private channel with us before sharing any files.

### What we’d do together

1. **Walk through one example.** Bring a fictional or redacted document and a blank copy of your spreadsheet or form. Together we’ll identify the fields your team needs and the decisions a person should make.
2. **Review a sample in your format.** We’ll show how the extracted values fit your columns, where the original figures came from and how exceptions would appear to a reviewer.
3. **Decide whether to run a pilot.** If the sample looks useful, we’ll agree on targets and compare QuoteTrace with manual entry on fresh documents. We’ll measure time per document including review, field accuracy, the share needing a human check and any incorrect totals that slip through.

**The outcome we’re aiming for** is less time spent retyping figures while your team retains control over exceptions and payment decisions. At the end of a pilot, you’d have a sample output, a comparison with your current process and a recommendation on where automation is worth pursuing.

## Technical reference

<details>
<summary>Run the demo locally and inspect the sample records</summary>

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

</details>

<details>
<summary>Data handling, optional AI review and extraction limits</summary>

The synchronous Python server reads uploads in memory. It has no upload history or login. Keep it on a trusted machine. On a hosted preview, the server runs on that Cloud machine, so use fictional PDFs. The exported JSON contains document text.

Local extraction works without credentials. For optional live review, set the server environment variable `GEMINI_API_KEY` before startup. Override `GEMINI_MODEL` if needed. Each review requires separate consent. Use only permitted material. Keep client, employer and restricted data out of Gemini. Provider failures leave extraction and export available.

The parser targets simple English NZD-style quotes. A bare dollar sign or number relies on this assumption. Currency and adjustment keywords are conservative heuristics. The parser does not assess expiry relative to today, calculate tax rates or validate line items. Partial scans on text-heavy pages can be missed. An arithmetic match never approves payment.

QuoteTrace attempts English OCR when a page contains fewer than 20 non-whitespace characters. With explicit consent, Gemini receives page images, text and local extraction results for up to the first three pages. The demo tests use simulated Gemini responses.

</details>

<details>
<summary>Run the tests and reproduce the measurements</summary>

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

</details>
