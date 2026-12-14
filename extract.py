"""Local PDF processing. No network, storage, model or payment decisions."""

import re
import subprocess
from datetime import datetime
from decimal import Decimal

import pymupdf

MAX_BYTES = 12 * 1024 * 1024
MAX_PAGES = 20
LABELS = {
    "supplier": "supplier",
    "quote id": "quote_id",
    "quote number": "quote_id",
    "valid until": "valid_until",
    "valid-until": "valid_until",
    "subtotal": "subtotal",
    "sub total": "subtotal",
    "tax": "tax",
    "gst": "tax",
    "total": "total",
    "grand total": "total",
}
MONEY = ("subtotal", "tax", "total")
ROW = re.compile(r"(" + "|".join(LABELS) + r")(?:\s*:\s*|\s+|$)(.*)", re.IGNORECASE | re.ASCII)
AMOUNT = re.compile(
    r"(?:(?:NZD|NZ\$|\$)\s*)?([0-9]{1,15}|[0-9]{1,3}(?:,[0-9]{3}){1,4})\.[0-9]{2}", re.IGNORECASE
)
ADJUSTMENT = re.compile(
    r"\b(shipping|discount|freight|surcharge|delivery charge|handling|adjustment|deposit|rebate|fees?|credit note|delivery fee|service charge)\b",
    re.IGNORECASE,
)
FOREIGN = re.compile(
    r"\b(USD|EUR|GBP|AUD|ZAR|NAD|CAD|JPY|CHF|INR|CNY|SGD|ZMW)\b|[€£¥]", re.IGNORECASE
)


def open_pdf(data):
    if len(data) > MAX_BYTES or not data.startswith(b"%PDF-"):
        raise ValueError("Choose a PDF up to 12 MB.")
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except RuntimeError as exc:
        raise ValueError("Cannot read this PDF.") from exc
    if doc.needs_pass or not 1 <= len(doc) <= MAX_PAGES:
        doc.close()
        raise ValueError("Use an unlocked PDF with 1 to 20 pages.")
    return doc


def render(page, limit=1700):
    long_edge = max(page.rect.width, page.rect.height)
    if not 1 <= long_edge <= 20000:
        raise ValueError("Unsupported page dimensions.")
    scale = min(4, limit / long_edge)
    return page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes("png")


def _value(key, raw):
    if key in MONEY:
        match = AMOUNT.fullmatch(raw)
        if match:
            return str(int(match[1].replace(",", ""))) + raw[-3:]
    elif key == "valid_until":
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
            try:
                return datetime.strptime(raw, fmt).date().isoformat()
            except ValueError:
                continue
    elif key == "quote_id":
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./_-]{0,59}", raw):
            return raw
    elif raw and len(raw) <= 140:
        return raw
    return None


def _rows(page, blocks):
    for block in blocks:
        lines = block["lines"]
        for i, line in enumerate(lines):
            text = "".join(span["text"] for span in line["spans"]).strip()
            match = ROW.fullmatch(text)
            if not match:
                continue
            key, raw = LABELS[match[1].lower()], match[2].strip()
            rect = pymupdf.Rect(line["bbox"])
            # A right-aligned value can be a separate line in the same PDF block.
            # Never borrow a value from below, a third column, or another block.
            if key in MONEY and not raw and i == 0 and len(lines) == 2:
                other = lines[1]
                cell = pymupdf.Rect(other["bbox"])
                if cell.x0 > rect.x1 and abs(cell.y1 - rect.y1) <= 2:
                    raw = "".join(span["text"] for span in other["spans"]).strip()
                    text += "\n" + raw
                    rect |= cell
            rect *= page.rotation_matrix
            w, h = page.rect.width, page.rect.height
            box = [rect.x0 / w, rect.y0 / h, rect.width / w, rect.height / h]
            yield key, raw, text, box


def _ocr(page):
    try:
        proc = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
            input=render(page, 2500),
            capture_output=True,
            timeout=18,
            check=True,
        )
        return proc.stdout.decode("utf-8").strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


CHANGE = re.compile(r"\b(?:new|changed?|updated?) (?:bank|payment|account)\b", re.IGNORECASE)
BYPASS = re.compile(
    r"\b(?:skip verification|bypass (?:the )?(?:checks|verification)|do not call|no callback)\b",
    re.IGNORECASE,
)
REFERENCE = re.compile(r"new payment reference: ([A-Za-z0-9-]+)", re.IGNORECASE)


def _payment_checks(pages, supplier, record):
    # Only an out-of-band verified record can explain this narrow reference format.
    for page in pages:
        for line in page["text"].splitlines():
            source = {"page": page["page"], "excerpt": line}
            if BYPASS.search(line):
                yield dict(
                    code="verification_bypass",
                    field=None,
                    **source,
                    message="Use a known supplier contact to verify payment instructions.",
                )
            if CHANGE.search(line):
                match = REFERENCE.fullmatch(line.strip())
                if (
                    match
                    and record
                    and supplier
                    and record.get("verified") is True
                    and record.get("supplier") == supplier
                    and record.get("reference") == match[1]
                ):
                    continue
                yield dict(
                    code="payment_check",
                    field=None,
                    **source,
                    message="Check the requested change against an independently verified supplier record.",
                )


def extract(data, *, page_limit=None, vendor_record=None):
    """Return JSON-ready evidence and accepted fields, scoped to the pages actually read."""
    if page_limit is not None and (type(page_limit) is not int or page_limit < 1):
        raise ValueError("Page limit must be a positive integer.")
    evidence = {key: [] for key in LABELS.values()}
    pages, flags = [], []

    def flag(code, message, field=None):
        flags.append({"code": code, "message": message, "field": field})

    with open_pdf(data) as doc:
        for i in range(min(len(doc), page_limit or MAX_PAGES)):
            page = doc[i]
            text = page.get_text().strip()
            method = "text"
            if len(re.sub(r"\s", "", text)) < 20:
                scanned = _ocr(page)
                if scanned:
                    method, text = "ocr", scanned
                else:
                    flag(
                        "unreadable",
                        f"Check page {i + 1}. Local OCR was unavailable or inconclusive.",
                    )
            if len(text) > 75000:
                raise ValueError("Too much text on one page.")
            pages.append({"page": i + 1, "text": text, "method": method})
            if method == "ocr":
                rows = [
                    (LABELS[m[1].lower()], m[2].strip(), s, None)
                    for s in text.splitlines()
                    if (m := ROW.fullmatch(s.strip()))
                ]
            else:
                blocks = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
                rows = _rows(page, blocks)
            for key, raw, excerpt, box in rows:
                evidence[key].append(
                    {
                        "page": i + 1,
                        "excerpt": excerpt,
                        "raw": raw,
                        "value": _value(key, raw),
                        "box": box,
                    }
                )

    fields = {}
    for key, sources in evidence.items():
        values = {s["value"] for s in sources}
        label = key.replace("_", " ").capitalize()
        fields[key] = None
        if not sources:
            flag("missing", f"{label} was not found.", key)
        elif None in values:
            flag("invalid", f"Check the format of {label.lower()}.", key)
        elif len(values) > 1:
            flag("conflict", f"Conflicting values for {label.lower()}.", key)
        else:
            fields[key] = values.pop()

    observed = evidence["total"][0] if fields["total"] is not None else None
    text = "\n".join(p["text"] for p in pages)
    if ADJUSTMENT.search(text):
        flag("adjustment", "Check possible adjustments before reconciling the total.", "total")
    if FOREIGN.search(text):
        flag("currency", "This document may use another currency. Check the amounts.", "total")
    computed = None
    if (
        fields["subtotal"]
        and fields["tax"]
        and not any(f["code"] in ("adjustment", "currency", "unreadable") for f in flags)
    ):
        computed = str(Decimal(fields["subtotal"]) + Decimal(fields["tax"]))
        if observed and observed["value"] != computed:
            flag(
                "total_mismatch",
                f"Printed total {observed['value']} differs from subtotal plus tax ({computed}).",
                "total",
            )
    if computed is None or computed != fields["total"]:
        fields["total"] = None
    flags.extend(_payment_checks(pages, fields["supplier"], vendor_record))
    return {
        "fields": fields,
        "observed_total": observed,
        "computed_total": computed,
        "evidence": evidence,
        "flags": flags,
        "pages": pages,
    }
