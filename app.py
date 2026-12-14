"""Run with python app.py. PDFs are handled in memory for one request at a time."""

import argparse
import json
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from extract import MAX_BYTES, extract, open_pdf, render
from review import ProviderError, review

ROOT = Path(__file__).resolve().parent
STATIC = {
    "/Inter.woff2": ("static/Inter.woff2", "font/woff2"),
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("static/style.css", "text/css"),
    "/app.js": ("static/app.js", "text/javascript"),
    "/logo.svg": ("static/logo.svg", "image/svg+xml"),
}
SAMPLES = ("discrepancy", "balanced", "holdout", "inline")
PUBLIC = {
    case["sha256"]
    for name in ("invoice_probe", "invoice_pro")
    for case in json.loads((ROOT / "eval" / (name + ".json")).read_text())
}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass

    def send(self, body, mime="application/json", status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in STATIC:
            file, mime = STATIC[path]
            return self.send((ROOT / file).read_bytes(), mime)
        for sample in SAMPLES:
            if path == f"/samples/{sample}.pdf":
                return self.send(
                    (ROOT / "eval" / "fixtures" / f"{sample}.pdf").read_bytes(), "application/pdf"
                )
        self.send({"error": "Not found."}, status=404)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path not in ("/review", "/extract", "/page"):
            return self.send({"error": "Not found."}, status=404)
        if self.headers.get_content_type() != "application/pdf":
            return self.send({"error": "Expected a PDF."}, status=415)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send({"error": "Cross-site request denied."}, status=403)
        consent = self.headers.get("X-Review-Consent") == "yes"
        if url.path == "/review" and not consent:
            return self.send({"error": "Explicit consent is required."}, status=403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                return self.send({"error": "Choose a PDF up to 12 MB."}, status=413)
            data = self.rfile.read(size)
            if len(data) != size:
                raise ValueError
            if url.path == "/page":
                page = int(parse_qs(url.query).get("n", ["1"])[0])
                with open_pdf(data) as doc:
                    if not 1 <= page <= len(doc):
                        raise ValueError
                    return self.send(render(doc[page - 1], 2000), "image/png")
            if url.path == "/extract":
                return self.send(extract(data))
            if sha256(data).hexdigest() in PUBLIC:
                return self.send({"error": "Benchmark documents are local only."}, status=403)
            return self.send(review(data, consent=consent))
        except ProviderError as exc:
            self.send({"error": str(exc)}, status=502)
        except (ValueError, RuntimeError, OverflowError, IndexError):
            self.send(
                {"error": "Cannot read this page. Choose an unlocked PDF with 1 to 20 pages."},
                status=400,
            )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--host", default="127.0.0.1")
    args.add_argument("--port", type=int, default=3000)
    config = args.parse_args()
    with HTTPServer((config.host, config.port), Handler) as server:
        print(f"QuoteTrace running on http://{config.host}:{server.server_port}", flush=True)
        server.serve_forever()
