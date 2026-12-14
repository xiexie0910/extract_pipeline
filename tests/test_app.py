import json
import os
import unittest
from http.client import HTTPConnection
from io import BytesIO
from threading import Thread
from unittest.mock import patch

from app import Handler, HTTPServer
from tests.test_extract import FIXTURES, HEADER, pdf
from tests.test_safety import ROWS


def response(items):
    body = {"candidates": [{"content": {"parts": [{"text": json.dumps(items)}]}}]}
    return BytesIO(json.dumps(body).encode())


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.data = (FIXTURES / "discrepancy.pdf").read_bytes()
        self.item = {"kind": "unclear_label", "page": 1, "excerpt": "Total\n150.00"}
        self.provider = self.enterContext(patch("review.urlopen"))
        self.enterContext(patch.dict(os.environ, GEMINI_API_KEY="local-mock"))

    def post(self, path, consent=False):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        headers = {"Content-Type": "application/pdf"}
        if consent:
            headers["X-Review-Consent"] = "yes"
        connection.request("POST", path, self.data, headers)
        res = connection.getresponse()
        body = res.read()
        connection.close()
        return res.status, body if body.startswith(b"\x89PNG") else json.loads(body)

    def test_local_extract_and_render(self):
        status, result = self.post("/extract")
        self.assertEqual(status, 200)
        self.assertEqual(result["observed_total"]["value"], "150.00")
        self.assertIsNone(result["fields"]["total"])
        self.assertEqual(result["computed_total"], "115.00")
        self.assertTrue(self.post("/page?n=1")[1].startswith(b"\x89PNG"))
        self.assertEqual(self.post("/page?n=0")[0], 400)
        self.provider.assert_not_called()

    def test_explicit_consent(self):
        self.assertEqual(self.post("/review")[0], 403)
        self.provider.assert_not_called()

    def test_scoped_gemini_http(self):
        self.data = pdf(
            HEADER, ROWS, "Normal production terms apply.", "Supplier: SECRET-FOUR\nTotal: 399.00"
        )
        self.provider.return_value = response([dict(self.item, page=2, excerpt="Total: 0.30")])
        status, result = self.post("/review", True)
        self.assertEqual(status, 200)
        self.assertIn("next_step", result["suggestions"][0])
        self.assertNotIn("fields", result)
        data = self.provider.call_args.args[0].data
        self.assertNotIn(b"SECRET-FOUR", data)
        self.assertNotIn(b"399.00", data)
        parts = json.loads(data)["contents"][0]["parts"]
        self.assertEqual(sum("inlineData" in p for p in parts), 3)

    def test_shape_and_citations(self):
        for bad in (
            dict(self.item, page=True),
            dict(self.item, page=2),
            dict(self.item, kind="approve"),
            dict(self.item, excerpt="invented"),
            dict(self.item, total="1"),
            dict(self.item, excerpt=" "),
            dict(self.item, next_step="pay"),
            dict(self.item, kind="fraud"),
        ):
            with self.subTest(bad=bad):
                self.provider.return_value = response([bad])
                self.assertEqual(self.post("/review", True)[0], 502)

    def test_failure_separate(self):
        before = self.post("/extract")
        self.provider.side_effect = TimeoutError("do not expose")
        status, error = self.post("/review", True)
        self.assertEqual(status, 502)
        self.assertNotIn("do not expose", str(error))
        self.assertEqual(before, self.post("/extract"))

    def test_missing_key(self):
        os.environ.pop("GEMINI_API_KEY")
        self.assertEqual(self.post("/review", True)[0], 502)
        self.provider.assert_not_called()

    def test_corrupt_file(self):
        for data in (b"bad", b"%PDF-invalid"):
            self.data = data
            self.assertEqual(self.post("/extract")[0], 400)

    def test_citation_must_match_the_claimed_page(self):
        self.data = pdf(HEADER, ROWS, "Other page showing a different amount")
        self.provider.return_value = response([dict(self.item, excerpt="Total: 0.30", page=3)])
        self.assertEqual(self.post("/review", True)[0], 502)

    def test_public_document_blocked_even_with_consent(self):
        from hashlib import sha256

        with patch("app.PUBLIC", {sha256(self.data).hexdigest()}):
            self.assertEqual(self.post("/review", True)[0], 403)
        self.provider.assert_not_called()
