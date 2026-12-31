"""Run with pgserver installed. Uses a disposable local cluster only."""

import tempfile, pgserver, psycopg
from tracker import *


def fixture(n, amount="3 Crore", area="DHA Phase 5, Lahore", beds=4):
    return f"""<article><a aria-label="Listing link" href="/Property/test-{n}-1-1.html" title="Example {n}"></a>
    <div class="db1aca2f">{area}</div><span aria-label="Price">PKR {amount}</span>
    <span class="_5ca8f903">{beds}</span><span class="_5ca8f903">3</span><span class="_5ca8f903">10 Marla</span></article>"""


def test():
    assert (
        price("PKR 1 Crore 50 Lakh") == 15000000 and price("PKR 22,000,000") == 22000000
    )
    assert size("1 Kanal") == 5445 and size("2,500 sq ft") == 2500
    with tempfile.TemporaryDirectory() as tmp:
        server = pgserver.get_server(Path(tmp))
        with psycopg.connect(server.get_uri(), autocommit=True) as db:
            db.execute(Path("market.sql").read_text())
            first = (
                "1 to 2 of 3 Houses"
                + fixture(1)
                + fixture(2, "5 Crore")
                + fixture(2, "5 Crore")
            )
            second = "3 to 3 of 3 Houses" + fixture(3, "1 Crore", "Johar Town, Lahore")
            try:
                scan(db, lambda p: first if p == 1 else "captcha")
            except RuntimeError:
                pass
            assert not report(db)["items"]
            assert db.execute(
                "select checkpoint,duplicates,status from runs"
            ).fetchone() == (1, 1, "failed")
            scan(db, lambda p: second if p == 2 else "")
            assert db.execute(
                "select mean_price,priced from averages where area like 'DHA%'"
            ).fetchone() == (40000000, 2)
            scan(
                db,
                lambda p: (
                    "1 to 2 of 3 Houses"
                    + fixture(1, "2 Crore", beds=5)
                    + fixture(2, "6 Crore")
                    if p == 1
                    else second
                ),
            )
            data = report(db)
            assert data["runs"][0]["stats"] == dict(
                observed=3, new=0, up=1, down=1, flat=1, details=1, unpriced=0
            )
            assert len(data["items"]) == 3 and len(data["items"][0]["h"]) == 2
            try:
                scan(db, lambda p: "captcha")
            except RuntimeError:
                pass
            assert report(db)["items"] == data["items"]
            print(
                "PASS: rollback, resume, duplicates, history, prices, area means and source failure"
            )
        server.cleanup()


if __name__ == "__main__":
    test()
