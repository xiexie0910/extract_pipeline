# 0001 · Separate observations, decisions and advice

Accepted for the rebuild, 2026-12-14.

1. Use the PDF text layer first. On a page with fewer than 20 non-whitespace characters, try local English Tesseract. A failed read blocks reconciliation. Mixed pages need manual inspection.
2. Recognise labelled inline values. For a detached money cell, require a block with exactly two text lines, a label first and the value to its right. Their bottom edges must align within two PDF points. Run the same full-field grammar in both cases. This sacrifices coverage when a PDF writer puts the cells in different blocks. It prevents a loose search from taking a price from the next row or page.
3. Keep cents, grouping, date validation, conflicts and reconciliation in extract.py. A quote expiry requires a valid-until label. Recognised adjustments or foreign currencies block the simple calculation. Compare the printed amount with the calculated one and preserve both. Only the original printed amount can populate the accepted field.
4. Send Gemini page images, page text and scoped local results after explicit consent. Re-extract the permitted prefix to prevent later-page flags or values leaking through derived results. Reject unrecognised properties and invented excerpts. Python owns the action text. This narrows the advice but prevents a model response from writing financial fields or issuing payment decisions.
5. Persist benchmark metrics and provenance only. The synchronous server intentionally handles one request at a time. OCR and provider latency can stall other requests. Keep this a local, single-reviewer tool.
