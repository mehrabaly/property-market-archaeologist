# Property Market Archaeologist · Lahore

[Dashboard](https://mehrabaly.github.io/property-market-archaeologist/) · [Simulated example](https://mehrabaly.github.io/property-market-archaeologist/example.html)

The production entry point is tracker.py. The original scraper.py, database.py, database_test.py, property_schema.py and zameen_scraper.py are legacy code and are not run by the workflow.

## Setup

Use Python 3.12. Install with `pip install -r requirements.txt`. Build an empty report and a separate simulated report with `python preview.py`. Open site/index.html. Run the isolated PostgreSQL checks with `pip install pgserver` and `python verify.py` on Linux.

Set DATABASE_URL in a private .env locally and as a GitHub Actions repository secret. Use a fresh Supabase PostgreSQL **session** pooler URI with TLS (sslmode=require), port 5432, and a URL-encoded password. The role needs permission to create the private market schema. Never commit the URI. Enable GitHub Pages using GitHub Actions. Run Lahore market from Actions manually for first sync. Scheduled at 06:17 and 18:17 Pakistan time, subject to GitHub delays and inactivity rules. Missing credentials skip collection. No automated bypass of source restrictions. Only run with permission to collect and publish the listing data.

## Data and operations

Each page stores changed versions and timestamped observations in one transaction. Retry manually within ten hours to resume a failed scan. After that a fresh scan starts. Check market.runs for diagnostics. Failed scans remain recorded but are excluded from averages. Check market.averages for per-scan means by exact displayed locality, not inferred parent boundaries. No listing is automatically marked sold. Review source markup, pagination and access if coverage falls or challenges appear. Plot units default to 272.25 ft² per marla per the original project. Review regional conventions before using these estimates.

Only the latest 90 days of completed observations are embedded in the public HTML. Data in PostgreSQL has no automatic expiry. Monitor database usage and Pages payload size, especially on a free plan. For a large archive use paginated serving before the site becomes too large. The trend window limits observed durations and first sightings. Ad price increases do not establish manipulation. No household demographics are collected.

## Verification on a Windows PC

Download the repository ZIP from GitHub, extract it to a permanent folder, and open StartMarket.cmd using Windows with Python 3.12 installed. The launcher installs Chromium and the dependencies into a local virtual environment. It opens the project's SQL editor and copies a one-time setup query to your clipboard. Run that query once under the new property account. Copy the desktop_key result into the hidden console prompt. It is stored using Windows Credential Manager. Never put it in a public file or chat. If already configured on this PC, no SQL is needed. An existing role will cause the setup query to stop rather than replace it.

Select the optional scheduled task for 06:27 and 18:27 PC time. The PC must be awake with your account logged in. Windows Task Scheduler lists it as LahoreMarket-abfteuohergtyxqfvjkz. The cloud schedule remains active. A database lock prevents concurrent scans. A scheduled run skips collection when a completed report is under 11 hours old. To disable desktop scheduling, delete only this named task.

If the verification prompt appears, the browser comes forward and a sound plays. Complete verification in that exact window within 15 minutes. The collector waits for the correct listing page, then resumes. It never answers the challenge. A refusal or persistent block may still prevent collection. Only run where permitted. Closing the window preserves previously committed pages for retry within ten hours. A successful desktop run updates Supabase and site/index.html. GitHub Pages refreshes on the next workflow run or manual Actions dispatch. The cloud browser cannot be controlled from this PC.

Run python test_render.py for page-state unit tests. Run python check_browser.py for the isolated browser fixture, which tests automatic resumption and timeout without real source requests. The live workflow runs this fixture before collection.
