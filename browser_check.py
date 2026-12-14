"""Exercise Chromium against the real HTTP handler. Only provider transport is mocked."""

import json
import os
import shutil
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from app import Handler, HTTPServer
from tests.test_app import response
from tests.test_extract import FIXTURES


def check(browser, url, provider, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(8000)
    page.goto(url)
    expect(page.locator("#checks")).to_contain_text("Total mismatch")
    expect(page.locator("#preview")).to_be_visible()
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.click("#choose")
    page.get_by_text("Wayfinding panels.pdf").click()
    expect(page.locator("#fields")).to_contain_text("$1,419.79")
    page.locator(".cite").last.click()
    expect(page.locator("#page")).to_have_text("2 / 2")
    expect(page.locator("#highlight")).to_be_visible()
    page.click("#text")
    expect(page.locator("#transcript")).to_contain_text("1,419.79")
    page.click("#pdf")
    page.click("#plus")
    expect(page.locator("#zoom")).to_have_text("120%")
    page.click("#expand")
    page.keyboard.press("Escape")
    expect(page.locator("#expand")).to_have_attribute("aria-label", "Expand document")
    with page.expect_file_chooser() as chooser:
        page.click("#upload")
    chooser.value.set_files(FIXTURES / "discrepancy.pdf")
    expect(page.locator("#checks")).to_contain_text("$115.00")
    expect(page.locator("#fields")).to_contain_text("$150.00")
    page.click("#review")
    expect(page.locator("#send")).to_be_disabled()
    page.check("#agree")
    page.click("#cancel")
    provider.assert_not_called()
    page.click("#review")
    expect(page.locator("#agree")).not_to_be_checked()
    page.check("#agree")
    provider.return_value = response(
        [{"kind": "unclear_label", "page": 1, "excerpt": "Total\n150.00"}]
    )
    page.click("#send")
    expect(page.locator("#suggestions")).to_contain_text("Unclear label")
    provider.assert_called_once()
    page.locator("#suggestions .cite").click()
    expect(page.locator("mark")).to_contain_text("150.00")
    with page.expect_download() as download:
        page.click("#export")
    result = json.loads(download.value.path().read_text())
    assert result["filename"] == "discrepancy.pdf"
    assert result["fields"]["total"] is None
    assert result["observed_total"]["value"] == "150.00"
    assert result["computed_total"] == "115.00"
    assert result["review"]["suggestions"][0]["page"] == 1
    page.click("#choose")
    page.get_by_text("Tern Print Studio – revised.pdf").click()
    expect(page.locator("#checks")).to_contain_text("Totals match")
    expect(page.locator("#suggestions")).to_be_empty()
    assert not errors, errors
    print(
        "PASS Chromium",
        width,
        "px · upload, local checks, citation, consent, mock Gemini, JSON, reset",
    )
    page.close()


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server, sync_playwright() as p:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            browser = p.chromium.launch(executable_path=shutil.which("chromium"))
            for width in (1366, 390):
                with (
                    patch("review.urlopen") as provider,
                    patch.dict(os.environ, GEMINI_API_KEY="fake"),
                ):
                    check(browser, f"http://127.0.0.1:{server.server_port}/", provider, width)
            browser.close()
        finally:
            server.shutdown()
            worker.join()
