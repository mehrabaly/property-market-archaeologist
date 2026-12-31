"""Offline Chromium test with intercepted fixture pages. Never calls Zameen."""

import shutil
from playwright.sync_api import sync_playwright
from tracker import rendered_listing, url, parse, VerificationRequired


def smoke():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
            chromium_sandbox=True,
        )
        tab = browser.new_page()
        fixture = """<title>Security check</title><body>Waiting for fixture
        <script>setTimeout(()=>{document.title='Houses';document.body.innerHTML=`1 to 1 of 1 Houses
        <article><a href="/Property/example-987-1-1.html">House</a>
        <div aria-label="Location">Test locality</div><span aria-label="Price">3 Crore</span>
        <span aria-label="Area">10 Marla</span></article>`},1800)</script></body>"""
        tab.route(
            "**/*",
            lambda route: route.fulfill(
                status=503, content_type="text/html", body=fixture
            ),
        )
        response = tab.goto(url(1))
        html = rendered_listing(tab, url(1), response, interactive=True, wait_seconds=6)
        assert parse(html, 1)[3][0][1]["price"] == 30000000
        tab.unroute("**/*")
        tab.route(
            "**/*",
            lambda route: route.fulfill(
                status=401,
                content_type="text/html",
                body="<title>Security check</title>",
            ),
        )
        try:
            rendered_listing(
                tab, url(2), tab.goto(url(2)), interactive=True, wait_seconds=1
            )
        except VerificationRequired:
            pass
        else:
            raise AssertionError("Expected verification timeout")
        browser.close()
    print(
        "PASS: simulated browser pause, same-tab resume, parsing and verification timeout",
        flush=True,
    )


if __name__ == "__main__":
    smoke()
