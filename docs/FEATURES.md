# Workflow and checks

| Workflow | Owner | Exercise | Inspect |
| --- | --- | --- | --- |
| Sample or upload to local check | app.py, extract.py | python app.py | Source document, extracted fields and flags |
| Trace an amount and compare totals | extract.py | python -m unittest -v tests.test_extract | observed_total, computed_total, fields.total, evidence.total |
| Scans, dates, ambiguity and payments | extract.py | python -m unittest -v tests.test_safety | Page method, flags and candidate pages |
| Optional consent and provider errors | review.py, app.py | python -m unittest -v tests.test_app | Mock request scope, HTTP status and exact excerpts |
| Upload, select a citation, consent, export | index.html, static/ | python browser_check.py | Downloaded JSON, reset and browser errors at two sizes |
| Score fixture decisions | benchmark.py | python benchmark.py | eval/local.json and eval/runs.sqlite3 |
| Evaluate public documents and payment prompts | benchmark.py | See eval/README.md | Suite-specific results and review checklist |

## Local HTTP contract

Send raw PDF bytes with Content-Type application/pdf. POST /extract returns fields, evidence, observed_total, computed_total, flags and pages. POST /page?n=1 returns the first page as a PNG. POST /review also needs X-Review-Consent set to yes and returns model, pages_reviewed and suggestions. A missing consent gives 403. A missing key, provider error or invalid response gives 502. JSON export adds schema_version, filename and a separate nullable review.

The browser sends the PDF again to its own server to render each view. The optional provider receives at most the first three rendered pages and their scoped text and results. It never receives the PDF binary, browser filename, vendor register or expected answers.
