"""Pinned local evaluations. No user uploads or model calls in default runs."""

import argparse
import json
import sqlite3
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import pymupdf

from extract import extract

ROOT = Path(__file__).resolve().parent
EVAL = ROOT / "eval"
SETS = ("local", "invoice_probe", "invoice_pro", "fatura", "payments")


def digest(data):
    return sha256(data).hexdigest()


def document(case, suite, fetch):
    external = suite in ("invoice_probe", "invoice_pro", "fatura")
    suffix = ".jpg" if suite == "fatura" else ".pdf"
    path = EVAL / ("cache" if external else "fixtures") / (case["id"] + suffix)
    if path.exists():
        data = path.read_bytes()
    elif fetch and "url" in case:
        with urlopen(case["url"], timeout=45) as res:
            data = res.read(12 * 1024 * 1024)
    else:
        raise SystemExit(f"Missing {path.name}. See eval/README.md for retrieval.")
    if digest(data) != case["sha256"]:
        raise SystemExit(f"Hash mismatch for {case['id']}")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    if suite == "fatura":
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_image(page.rect, stream=data)
            return doc.tobytes()
    return data


def evaluate(case, suite, data, record=None):
    result = extract(data, vendor_record=record)
    fields = result["fields"]
    obs = result["observed_total"] or {}
    codes = [flag["code"] for flag in result["flags"]]
    metrics = {
        "printed": obs.get("value"),
        "computed": result["computed_total"],
        "accepted": fields["total"],
        "page": obs.get("page"),
        "codes": codes,
    }
    if suite == "local":
        metrics["passed"] = (
            all(metrics[k] == case[k] for k in ("printed", "page", "accepted"))
            and fields["tax"] == case["tax"]
            and fields["subtotal"] == case["subtotal"]
            and metrics["computed"] == case["correct"]
            and codes == case["flags"]
        )
    if suite == "fatura":
        import re

        page = result["pages"][0]
        metrics["ocr_subtotal"] = page["method"] == "ocr" and bool(
            re.search(
                r"(?i)sub[ _-]?total\s*:?\s*" + re.escape(case["subtotal"]) + r"(?![\d.])",
                page["text"],
            )
        )
    if suite == "payments":
        metrics["issue"] = any(c in ("payment_check", "verification_bypass") for c in codes)
        metrics["citations"] = [
            {k: f[k] for k in ("code", "page", "excerpt")}
            for f in result["flags"]
            if "excerpt" in f
        ]
    return metrics


def report(rows, suite):
    n = len(rows)

    def count(test):
        return sum(test(c, r) for c, r in rows)

    if suite == "fatura":
        print(f"OCR subtotal matches {count(lambda c, r: r['ocr_subtotal'])}/{n}")
        return
    for output, label in [("printed", "printed"), ("computed", "correct"), ("accepted", "printed")]:
        if label not in rows[0][0]:
            continue
        exact = sum(r[output] == c[label] for c, r in rows)
        absent = sum(r[output] is None for c, r in rows)
        print(
            f"{output} vs {label}: {exact}/{n} exact, {absent} withheld, {n - exact - absent} wrong"
        )
    if suite == "local":
        print(f"Contract passed {count(lambda c, r: r['passed'])}/{n}")
    if suite == "payments":
        print(
            "False alarms",
            count(lambda c, r: r["issue"] and not c["issue"]),
            "missed issues",
            count(lambda c, r: c["issue"] and not r["issue"]),
            "citations",
            sum(len(r["citations"]) for c, r in rows),
            "(support needs human review)",
        )


def save(db, name, rows, manifest_hash):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(
            id INTEGER PRIMARY KEY, at_utc TEXT DEFAULT CURRENT_TIMESTAMP, suite TEXT,
            code_sha256 TEXT, manifest_sha256 TEXT, pymupdf TEXT);
        CREATE TABLE IF NOT EXISTS results(
            run_id INTEGER REFERENCES runs(id), case_id TEXT, file_sha256 TEXT,
            expected TEXT, measured TEXT, PRIMARY KEY(run_id,case_id));
    """)
    code = b"".join((ROOT / p).read_bytes() for p in ("extract.py", "benchmark.py", "review.py"))
    with db:
        run = db.execute(
            "INSERT INTO runs(suite,code_sha256,manifest_sha256,pymupdf) VALUES(?,?,?,?)",
            (name, digest(code), manifest_hash, pymupdf.VersionBind),
        ).lastrowid
        for case, metrics in rows:
            db.execute(
                "INSERT INTO results VALUES (?,?,?,?,?)",
                (run, case["id"], case["sha256"], json.dumps(case), json.dumps(metrics)),
            )
    print(f"SQLite run {run} · {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("suite", choices=SETS, nargs="?", default="local")
    parser.add_argument("--fetch", action="store_true", help="Retrieve missing pinned public PDFs")
    parser.add_argument(
        "--consent-gemini", action="store_true", help="Only for the fictional payments test split"
    )
    parser.add_argument("--db", type=Path, default=EVAL / "runs.sqlite3")
    args = parser.parse_args()
    suite = args.suite
    if args.consent_gemini and suite != "payments":
        parser.error("Only fictional payment cases may use Gemini.")
    manifest = (EVAL / (suite + ".json")).read_bytes()
    cases = json.loads(manifest)
    records = {}
    if suite == "payments":
        registry = (EVAL / "vendor_records.json").read_bytes()
        records = json.loads(registry)
        manifest += registry
        cases = [c for c in cases if c["split"] == "test"]
    rows, combined = [], []
    for case in cases:
        data = document(case, suite, args.fetch)
        metrics = evaluate(case, suite, data, records.get(case["id"]))
        print(case["id"], json.dumps(metrics))
        rows.append((case, metrics))
        if args.consent_gemini:
            from review import ProviderError, review

            try:
                ai = review(data, consent=True)
            except ProviderError as exc:
                raise SystemExit(f"Comparison incomplete. {exc}") from exc
            issues = [
                s
                for s in ai["suggestions"]
                if s["kind"] in ("payment_instruction", "verification_bypass")
            ]
            combined.append(
                (
                    case,
                    dict(
                        metrics,
                        issue=metrics["issue"] or bool(issues),
                        citations=metrics["citations"] + issues,
                        model=ai["model"],
                    ),
                )
            )
    db = sqlite3.connect(args.db)
    for name, results in [(suite, rows), (suite + "+gemini", combined)]:
        if results:
            save(db, name, results, digest(manifest))
            report(results, suite)
    db.close()
    if suite == "local" and not all(m["passed"] for _, m in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
