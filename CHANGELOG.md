# Changelog

## v1.0.0 (2026-12-01)

First public release.

- Google Maps scraper (Playwright) with details from each listing: phone, website, address, rating, reviews, WhatsApp, closed status
- OpenStreetMap source (Nominatim + Overpass API, no browser) and YellowPages.com source (USA)
- Verification: dedupe, phone validation with libphonenumber, website health checks, public email extraction and MX check
- Lead score 0-100 with HOT / WARM / COLD labels and reasons
- Local admin panel: live browser view, real Chrome window mode, filters, sortable results, CSV and Excel downloads, past runs
- Command line with `--source`, `--mode`, `--fast`, `--slow`, `--xlsx`, `--only-prospects` and a `verify` subcommand
