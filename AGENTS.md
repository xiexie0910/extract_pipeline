# Working on QuoteTrace

1. Read GLOSSARY.md, docs/adr/0001-boundaries.md and docs/FEATURES.md. Trace the request from the UI through app.py to extract.py or review.py. State the expected example separately from the observed output.
2. Reproduce a failure on a fictional PDF. Keep a related example aside. Change the smallest owner of the decision. Never match fixture IDs or particular totals.
3. Keep prices as decimal strings, scope every citation, and preserve the accepted field on contract changes. Keep payment verification independent of PDFs. Keep extraction offline.
4. Run the commands in README.md and inspect exported JSON and SQLite. For UI changes run browser_check.py. Keep matched variants together in a split. Keep public probes local.
5. Review both correctness and maintainability. Update the audit, feature map and decisions when behavior changes. Record skipped checks and their reason. Never commit keys, private documents or exports.
