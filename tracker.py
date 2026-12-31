"""Lahore house sale tracker. Only completed scans feed the public report."""

import json, math, os, re, time, shutil, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import httpx
import psycopg
from psycopg.types.json import Jsonb
from bs4 import BeautifulSoup
from dotenv import load_dotenv

BASE = "https://www.zameen.com"
AGENT = "PropertyMarketArchaeologist"
MARLA = float(os.getenv("MARLA_SQFT", "272.25"))


def url(page):
    return f"{BASE}/Houses_Property/Lahore-1-{page}.html"


def quantity(text, units):
    text = re.sub(r"[,\s]", "", text.lower()).removeprefix("pkr").removeprefix("rs.")
    tokens = re.findall(
        r"(\d+(?:\.\d+)?)(" + "|".join(map(re.escape, units)) + ")", text
    )
    if tokens and "".join(n + u for n, u in tokens) == text:
        return round(sum(float(n) * units[u] for n, u in tokens), 2) or None


def price(s):
    value = quantity(
        s,
        {
            "arab": 1e9,
            "crore": 1e7,
            "lakh": 1e5,
            "lac": 1e5,
            "million": 1e6,
            "thousand": 1e3,
        },
    )
    if value:
        return round(value)
    m = re.fullmatch(r"(?:PKR\s*)?([\d,]+)", s.strip(), re.I)
    if m:
        return int(m[1].replace(",", "")) or None


def size(s):
    return quantity(
        s,
        {
            "marla": MARLA,
            "kanal": 20 * MARLA,
            "sq.ft.": 1,
            "sqft": 1,
            "squarefeet": 1,
            "sq.yd.": 9,
            "sqyd": 9,
            "sqm": 10.7639,
        },
    )


def parse(html, page):
    soup = BeautifulSoup(html, "html.parser")
    m = re.search(
        r"([\d,]+)\s+to\s+([\d,]+)\s+of\s+([\d,]+)\s+Houses",
        soup.get_text(" ", strip=True),
        re.I,
    )
    if not m:
        raise ValueError("Missing result count or access challenge")
    start, end, total = [int(x.replace(",", "")) for x in m.groups()]
    if not 1 <= start <= end <= total or (page == 1 and start != 1):
        raise ValueError("Invalid page range")
    rows = []
    for card in soup.select("article"):
        link = card.select_one('a[aria-label="Listing link"],a[href*="/Property/"]')
        if not link:
            continue
        href = urljoin(BASE, link.get("href", "")).split("?")[0]
        key = re.search(r"-(\d+)-\d+-\d+\.html$", href)
        if (
            not key
            or urlparse(href).hostname != "www.zameen.com"
            or not href.startswith(BASE + "/Property/")
        ):
            raise ValueError("Unrecognized listing URL")

        def read(selector):
            el = card.select_one(selector)
            return el.get_text(" ", strip=True) if el else ""

        area = read('[aria-label="Location"],.db1aca2f')
        if not area:
            raise ValueError("Missing locality")
        raw = read('[aria-label="Price"]') or next(
            (
                x
                for x in card.stripped_strings
                if price(x) and re.search("crore|arab|lac|lakh", x, re.I)
            ),
            "",
        )
        features = [x.get_text(" ", strip=True) for x in card.select("span._5ca8f903")]
        land = read('[aria-label="Area"]') or next((x for x in features if size(x)), "")
        rooms = [x for x in features if x.isdigit()]

        def room(name, i):
            val = read(f'[aria-label="{name}"]')
            num = re.search(r"\d+", val)
            return int(num[0]) if num else int(rooms[i]) if i < len(rooms) else None

        rows.append(
            (
                int(key[1]),
                dict(
                    title=(link.get("title") or read("h2"))[:300],
                    url=href,
                    area=area,
                    price=price(raw),
                    raw=raw,
                    land=land,
                    sqft=size(land),
                    beds=room("Beds", 0),
                    baths=room("Baths", 1),
                ),
            )
        )
    if len(rows) < end - start + 1 or not any(d["price"] for _, d in rows):
        raise ValueError("Incomplete listing cards or incompatible price markup")
    return start, end, total, rows


class VerificationRequired(ValueError):
    pass


def challenged(tab):
    return (
        bool(
            re.search(
                r"security check|captcha|verify (?:you|that)|human verification|just a moment",
                tab.title(),
                re.I,
            )
        )
        or tab.locator(
            'iframe[src*="hcaptcha.com"]:visible, iframe[title*="challenge" i]:visible, iframe[src*="recaptcha/api2/bframe"]:visible'
        ).count()
        > 0
    )


def notify(tab):
    tab.bring_to_front()
    print(
        "ACTION REQUIRED: complete Zameen verification in the open browser. Leave the tab open. Waiting up to 15 minutes.",
        flush=True,
    )
    if sys.platform == "win32":
        import winsound

        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    else:
        print("\a", flush=True)


def rendered_listing(tab, target, response, interactive=False, wait_seconds=900):
    """Wait in the original tab. Never click, answer or reload a verification page."""
    from playwright.sync_api import (
        TimeoutError as BrowserTimeout,
        Error as BrowserError,
    )

    status = response.status if response else 0
    if status == 429 or (status in (401, 403) and not interactive):
        raise ValueError(f"Zameen access unavailable (HTTP {status})")
    if status >= 400 and status not in (401, 403, 503):
        raise ValueError(f"Zameen returned HTTP {status}")
    cards = tab.locator("article a[href*='/Property/']").first
    if interactive:
        deadline = time.monotonic() + 30
        alerted = False
        while time.monotonic() < deadline:
            if tab.is_closed():
                raise ValueError("Browser closed before verification finished")
            try:
                if challenged(tab):
                    if not alerted:
                        notify(tab)
                        alerted = True
                        deadline = time.monotonic() + wait_seconds
                elif tab.url.split("?")[0] == target and cards.count():
                    html = tab.content()
                    if re.search(
                        r"\d+\s+to\s+[\d,]+\s+of\s+[\d,]+\s+Houses",
                        BeautifulSoup(html, "html.parser").get_text(" ", strip=True),
                        re.I,
                    ):
                        if alerted:
                            print("Verified listing page loaded. Resuming.", flush=True)
                        return html
            except BrowserError:
                if tab.is_closed():
                    raise ValueError("Browser closed during scan") from None
            tab.wait_for_timeout(750)
        if alerted:
            raise VerificationRequired(
                "Verification timed out. Resume from the saved checkpoint."
            )
        raise ValueError(f"No listing page loaded (HTTP {status})")
    try:
        cards.wait_for(state="attached", timeout=30000)
    except BrowserTimeout:
        if challenged(tab):
            raise VerificationRequired(
                f"Zameen verification required (HTTP {status}). Run StartMarket.cmd on Windows."
            ) from None
        raise ValueError(
            f"Zameen: no rendered listings (initial HTTP {status})"
        ) from None
    if tab.url.split("?")[0] != target or challenged(tab):
        raise ValueError("Expected listing page was not served")
    return tab.content()


class ListingBrowser:
    """Render normal public pages. Never interact with a challenge or retry a denial."""

    def __init__(self, interactive=False):
        self.interactive = interactive
        self.robots = RobotFileParser()
        policy = httpx.get(
            BASE + "/robots.txt", headers={"User-Agent": AGENT}, timeout=30
        )
        self.robots.parse(policy.raise_for_status().text.splitlines())
        from playwright.sync_api import sync_playwright

        self.runtime = sync_playwright().start()
        self.browser = self.runtime.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
            chromium_sandbox=True,
            env={k: v for k, v in os.environ.items() if k != "DATABASE_URL"},
            headless=not interactive,
        )
        self.tab = self.browser.new_page()

    def __call__(self, page):
        target = url(page)
        if not self.robots.can_fetch(AGENT, target):
            raise ValueError("Path disallowed by robots.txt")
        time.sleep(max(4, self.robots.crawl_delay(AGENT) or 0))
        response = self.tab.goto(target, wait_until="domcontentloaded", timeout=45000)
        return rendered_listing(self.tab, target, response, self.interactive)

    def close(self):
        self.browser.close()
        self.runtime.stop()


def finish(db, r):
    db.execute(
        """insert into averages
      select run,area,count(*),count(price),avg(price),percentile_cont(.5) within group(order by price),
      avg(price/nullif(sqft,0)) from snapshots where run=%s group by run,area""",
        (r,),
    )
    db.execute(
        """with changes as (
      select a.price,b.price old,b.listing prior,a.details-'price'-'raw' <> b.details-'price'-'raw' changed
      from snapshots a left join lateral (select s.* from snapshots s join runs t on t.id=s.run
       where t.status='complete' and s.listing=a.listing order by run desc limit 1) b on true
       where a.run=%s)
      update runs set status='complete',finished=now(),error=null,stats=(select jsonb_build_object(
      'observed',count(*),'new',count(*) filter(where prior is null),'up',count(*) filter(where price>old),
      'down',count(*) filter(where price<old),'flat',count(*) filter(where price=old),
      'details',count(*) filter(where changed),'unpriced',count(*) filter(where price is null)) from changes)
      where id=%s""",
        (r, r),
    )


def scan(db, get=None, interactive=False):
    job = db.execute(
        """select id,checkpoint,pages,expected,width from runs where status in ('failed','running') and checkpoint>0
      and started>now()-interval '10 hours' order by id desc limit 1"""
    ).fetchone()
    r, last, pages, total, width = (
        job
        or db.execute(
            "insert into runs default values returning id,checkpoint,pages,expected,width"
        ).fetchone()
    )
    browser = None
    try:
        if get is None:
            browser = ListingBrowser(interactive)
            get = browser
        page = last + 1
        while not pages or page <= pages:
            start, end, count, rows = parse(get(page), page)
            if page == 1:
                total = count
                pages = math.ceil(count / end)
            elif start != (page - 1) * width + 1 or (page == pages and end < count):
                raise ValueError("Pagination changed during scan")
            if page == 1:
                width = end
            with db.transaction():
                payload = Jsonb(
                    [{"listing": k, "details": v} for k, v in dict(rows).items()]
                )
                source = "jsonb_to_recordset(%s::jsonb) as src(listing bigint, details jsonb)"
                db.execute(
                    "insert into versions(listing,details) select * from "
                    + source
                    + " on conflict(listing,details) do nothing",
                    (payload,),
                )
                added = db.execute(
                    "insert into observations(run,listing,version) select %s,src.listing,v.id from "
                    + source
                    + " join versions v using(listing,details) on conflict do nothing",
                    (r, payload),
                ).rowcount
                if not added:
                    raise ValueError("Repeated page")
                db.execute(
                    """update runs set checkpoint=%s,pages=%s,expected=%s,width=%s,duplicates=duplicates+%s,
                  status='running',error=null where id=%s""",
                    (page, pages, total, width, len(rows) - added, r),
                )
                if page == pages:
                    finish(db, r)
            print(f"Page {page}/{pages}: {added} unique", flush=True)
            page += 1
    except Exception as exc:
        msg = str(exc)[:200] if isinstance(exc, ValueError) else type(exc).__name__
        if isinstance(exc, VerificationRequired) and os.getenv("GITHUB_ACTIONS"):
            print(
                "::warning title=Human verification needed::Open StartMarket.cmd on your PC to resume this scan."
            )
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
                summary.write(
                    "### Zameen requires verification\nOpen StartMarket.cmd on the configured PC. The last complete report is preserved.\n"
                )
        db.execute("update runs set status='failed',error=%s where id=%s", (msg, r))
        print("Scan stopped:", msg, flush=True)
        raise RuntimeError(msg) from None
    finally:
        if browser:
            browser.close()


def report(db):
    rows = db.execute(
        """select listing,jsonb_agg(jsonb_build_array(extract(epoch from seen)::bigint,price,area,sqft,
      details->'beds',details->'baths',run,version) order by run),
      (array_agg(details order by run desc))[1] from snapshots join runs on runs.id=run
      where status='complete' and started>now()-interval '90 days' group by listing order by listing"""
    ).fetchall()
    runs = db.execute(
        "select to_jsonb(t) from (select * from runs order by id desc limit 200)t"
    ).fetchall()
    return dict(
        items=[dict(id=i, h=h, **d) for i, h, d in rows],
        benchmarks=(
            [
                list(row)
                for row in db.execute(
                    "select period,area,pkr,per_ft from market.benchmarks order by period desc,area"
                ).fetchall()
            ]
            if db.execute("select to_regclass('market.benchmarks')").fetchone()[0]
            else []
        ),
        runs=[v for v, in runs],
        marla=MARLA,
    )


def publish(data):
    out = Path("site")
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(
        Path("dashboard.html")
        .read_text()
        .replace(
            "/*DATA*/ null",
            json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"),
        ),
        encoding="utf8",
    )


def main(interactive=False):
    load_dotenv()
    with psycopg.connect(
        os.environ["DATABASE_URL"], autocommit=True, prepare_threshold=None
    ) as db:
        if db.execute("select to_regclass('market.runs')").fetchone()[0] is None:
            db.execute(Path("market.sql").read_text())
        db.execute("set search_path = market,pg_catalog")
        if not db.execute("select pg_try_advisory_lock(784213)").fetchone()[0]:
            if "scheduled" in sys.argv:
                print("Cloud collector active. No duplicate scan needed.")
                return
            raise SystemExit("Already running")
        try:
            if (not interactive or "scheduled" in sys.argv) and db.execute(
                "select exists(select 1 from runs where status='complete' and finished>now()-interval '11 hours')"
            ).fetchone()[0]:
                print(
                    "Recent complete scan found. Publishing without duplicate collection."
                )
            else:
                scan(db, interactive=interactive)
        finally:
            publish(report(db))


if __name__ == "__main__":
    if os.getenv("GITHUB_ACTIONS"):
        import subprocess

        subprocess.run(
            [sys.executable, "check_browser.py"],
            check=True,
            env={k: v for k, v in os.environ.items() if k != "DATABASE_URL"},
        )
    main("--interactive" in sys.argv)
