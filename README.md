# Property Market Archaeologist · Lahore

[Dashboard](https://mehrabaly.github.io/property-market-archaeologist/) · [Simulated example](https://mehrabaly.github.io/property-market-archaeologist/example.html)

The production entry point is tracker.py. The original scraper.py, database.py, database_test.py, property_schema.py and zameen_scraper.py are legacy code and are not run by the workflow.

## Setup

Use Python 3.12. Install with `pip install -r requirements.txt`. Build an empty report and a separate simulated report with `python preview.py`. Open site/index.html. Run the isolated PostgreSQL checks with `pip install pgserver` and `python verify.py` on Linux.

Set DATABASE_URL in a private .env locally and as a GitHub Actions repository secret. Use a fresh Supabase PostgreSQL **session** pooler URI with TLS (sslmode=require), port 5432, and a URL-encoded password. The role needs permission to create the private market schema. Never commit the URI. Enable GitHub Pages using GitHub Actions. Run Lahore market from Actions manually for first sync. Scheduled at 06:17 and 18:17 Pakistan time, subject to GitHub delays and inactivity rules. Missing credentials skip collection. No automated bypass of source restrictions. Only run with permission to collect and publish the listing data.

## Data and operations

Each page stores changed versions and timestamped observations in one transaction. Retry manually within ten hours to resume a failed scan. After that a fresh scan starts. Check market.runs for diagnostics. Failed scans remain recorded but are excluded from averages. Check market.averages for per-scan means by exact displayed locality, not inferred parent boundaries. No listing is automatically marked sold. Review source markup, pagination and access if coverage falls or challenges appear. Plot units default to 272.25 ft² per marla per the original project. Review regional conventions before using these estimates.

Only the latest 90 days of completed observations are embedded in the public HTML. Data in PostgreSQL has no automatic expiry. Monitor database usage and Pages payload size, especially on a free plan. For a large archive use paginated serving before the site becomes too large. The trend window limits observed durations and first sightings. Ad price increases do not establish manipulation. No household demographics are collected.
