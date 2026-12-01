# Maps Lead Extractor

**Free, local lead finder for agencies and freelancers.** Search a niche in a city ("dentist in Leeds"), collect the businesses from Google Maps, OpenStreetMap or YellowPages, then **verify** every lead and **score** how badly it needs a new website.

No paid API. No API key. No AI model. Just Python + Playwright, running on your own computer, with a web admin panel where you can **watch the browser work live**.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Playwright](https://img.shields.io/badge/browser-Playwright-2EAD33) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Platform](https://img.shields.io/badge/runs%20on-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Quick start (Windows)](#quick-start-windows)
- [Admin panel](#admin-panel)
- [Command line](#command-line)
- [Sources](#sources)
- [What "verified" means](#what-verified-means)
- [Lead score](#lead-score)
- [Output columns](#output-columns)
- [Project structure](#project-structure)
- [Responsible use](#responsible-use)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Features

- **3 sources, one format**: Google Maps (worldwide), OpenStreetMap via the free Overpass API (worldwide, open data), YellowPages.com (USA)
- **Admin panel** in your browser at `http://127.0.0.1:8765`, no extra packages needed
- **Live browser view**: see the page the scraper is on, the current URL and step, with an orange outline on the name, phone, website and address it is reading
- **Run modes**: live view in the panel, a **real visible Chrome window**, background only, or plain command line
- **Verification**: dedupe, phone validation (E.164, mobile vs landline), website checks (loads? HTTPS? mobile-friendly? outdated? parked? only a Facebook page?), public email from the website + MX record check
- **Lead score** 0-100 with HOT / WARM / COLD and a plain reason for every lead
- **Filters**: rating, reviews, website status, phone type, email/MX, label, verified, hide closed, text search
- **Exports**: CSV (opens cleanly in Excel), colour-coded Excel, filtered CSV, raw JSON backup
- **Past runs** saved locally, a **Stop** button that keeps what was collected
- **Polite by default**: random delays, a hard cap of 120 listings per run, and it **stops at bot checks** instead of trying to get past them

## How it works

```mermaid
flowchart LR
    A[Search: niche + city] --> B{Source}
    B -->|Google Maps| C[Playwright: scroll results, open each listing]
    B -->|YellowPages| D[Playwright: read result pages]
    B -->|OpenStreetMap| E[Overpass API: no browser]
    C --> F[Common lead format]
    D --> F
    E --> F
    F --> G[Verify: dedupe, phone, website, email + MX]
    G --> H[Score: HOT / WARM / COLD]
    H --> I[CSV / Excel / admin panel]
```

## Quick start (Windows)

1. Install **Python 3.10+** from python.org (tick **"Add Python to PATH"**).
2. Download this repo (green **Code** button → **Download ZIP**) and unzip it.
3. Open a terminal in the folder (type `cmd` in the folder's address bar) and run once:

   ```
   pip install -r requirements.txt
   python -m playwright install chromium
   ```

4. Double-click **`start_panel.bat`**. Your browser opens the admin panel.

macOS / Linux: same commands with `python3`, then `python3 admin_panel.py`.

## Admin panel

| Area | What you get |
|---|---|
| New search | source, niche, location, country (for phone checks), max listings, speed, website/email checks on/off, fast mode |
| How to watch it | **Live view here in the panel** (hidden browser, frames streamed to the panel) · **Real Chrome window on screen + live view** (uses your installed Google Chrome, else Playwright's Chromium) · **Background only** (lightest) |
| What it's doing | current step, progress bar (e.g. 12 / 30), current page URL, a "Just picked up" card with the last lead |
| Live log | every step, with phones, websites and emails highlighted and **NO WEBSITE** in red |
| Filters | min/max rating, min/max reviews, website (none / social only / weak / has one), valid or mobile phone, email / MX email, HOT·WARM·COLD, verified only, hide closed, search |
| Results | sortable table, Download filtered CSV, full CSV, Excel |
| Past runs | every run saved in `runs/`, click to reopen |

The panel listens on `127.0.0.1` only, so nothing is reachable from other devices. Use another port with `python admin_panel.py 8800`.

## Command line

```bash
# Google Maps, India, 30 listings
python maps_leads.py "dentist" --location "Pune" --max 30

# UK, open a real Chrome window, also save Excel
python maps_leads.py "dentist" --location "Leeds" --country GB --mode chrome --xlsx

# OpenStreetMap (free API, no browser)
python maps_leads.py "gym" --location "Manchester" --country GB --source osm

# YellowPages (USA)
python maps_leads.py "plumber" --location "Austin, TX" --country US --source yellowpages

# Only verified HOT/WARM prospects, slower and gentler
python maps_leads.py "salon" --location "London" --country GB --only-prospects --slow 2

# Re-run the checks on an earlier scrape without opening any browser
python maps_leads.py verify leads_google_maps_dentist_in_pune_20261201_1430_raw.json --country IN
```

| Option | Meaning |
|---|---|
| `--location`, `-l` | city or area |
| `--max`, `-m` | listings to collect (default 30, capped at 120) |
| `--country`, `-c` | 2-letter country for phone validation: `IN`, `GB`, `US`, `AU`, `AE` ... |
| `--source`, `-s` | `google_maps` (default), `osm`, `yellowpages` |
| `--mode` | `headless` (default, hidden) or `chrome` (real visible window); `--headful` = `--mode chrome` |
| `--fast` | Google Maps only: don't open each listing (fewer requests, short address) |
| `--slow 2` | multiply every delay |
| `--xlsx` | also write a colour-coded Excel file |
| `--no-verify` / `--offline` | skip website checks / check phones only |
| `--only-prospects` | keep only verified HOT and WARM leads |
| `--out`, `-o` | output CSV path |

## Sources

| Source | Coverage | How | Data | Notes |
|---|---|---|---|---|
| Google Maps | worldwide | Playwright | name, category, address, phone, website, rating, reviews, WhatsApp, closed status | richest data; Google's Terms of Service do not allow scraping |
| OpenStreetMap | worldwide | Nominatim + Overpass API | name, address, phone, website, email (sometimes), opening hours | open data under ODbL, credit **"© OpenStreetMap contributors"**; no ratings; fewer phones than Google |
| YellowPages.com | USA | Playwright | name, categories, address, phone, website, rating, review count, years in business | use a location like `Austin, TX`; their terms do not allow scraping |

OpenStreetMap understands common niche words (dentist, doctor, clinic, pharmacy, vet, restaurant, cafe, bar, gym, salon, spa, hotel, lawyer, accountant, real estate, plumber, electrician, mechanic, florist, optician, school ...). Anything else is matched against business names.

**Checked and not included** (they block automated browsers or hide contacts behind a login): Yell.com, Justdial, IndiaMART. Adding a source is one function in `sources.py` that returns rows in the common format.

## What "verified" means

Every lead goes through these checks:

1. **Duplicates removed**: same place, or same name + address. Branches sharing one phone are kept.
2. **Phone**: parsed with Google's `libphonenumber` (via `phonenumbers`), checked valid for the country, formatted as E.164, typed as mobile / landline.
3. **Closed businesses**: "permanently / temporarily closed" are flagged and never marked verified.
4. **Website** (if any): status code or down, HTTPS, mobile viewport, copyright year, load time, platform (WordPress, Wix ...), parked / "coming soon" pages, Facebook / directory pages instead of a real site, free builder sites.
5. **Email**: searched on the homepage and up to 3 contact/about pages (mailto links, Cloudflare-protected emails, `name [at] domain [dot] com`), then the email domain's **MX record** is checked. No email is ever sent.

`verified = yes` when the business is open and has a valid phone or an email whose domain has a mail server.

## Lead score

| Signal | Points |
|---|---|
| No website | +50 |
| Only a social / directory page | +45 |
| Website down, broken or parked | +40 |
| Free builder site | +15 |
| Not mobile-friendly | +15 |
| No HTTPS | +12 |
| Looks outdated (copyright 3+ years old) | +10 |
| Nearly empty page | +8 |
| Slow (over 4 s) | +5 |
| Valid phone | +10 |
| Email with a working mail server | +10 |
| Active business (20+ reviews) | +5 |

**HOT** 60+ · **WARM** 35-59 · **COLD** below 35 (capped at 100). The `score_reasons` column explains each score, handy for personalising outreach.

## Output columns

| Column | Meaning |
|---|---|
| `lead_label`, `score`, `score_reasons` | HOT/WARM/COLD, 0-100, why |
| `verified`, `verified_reasons` | yes/no and which checks passed |
| `name`, `category`, `address`, `rating`, `reviews`, `hours_note`, `closed` | from the source |
| `phone`, `phone_e164`, `phone_valid`, `phone_type`, `whatsapp` | phone as shown, normalised, valid?, mobile/landline |
| `website`, `site_kind` | `none`, `social_or_directory`, `free_builder`, `own_domain` |
| `site_status`, `site_https`, `site_mobile_ready`, `site_copyright_year`, `site_load_ms`, `site_platform`, `site_issues`, `site_title`, `site_final_url` | website checks |
| `email_best`, `emails`, `email_mx`, `email_matches_site` | best public email, all found, MX check, same domain as the site? |
| `maps_url`, `place_id`, `plus_code`, `source`, `years_in_business` | links and ids |

## Project structure

```
maps_leads.py     CLI, Google Maps scraper, verification, scoring, CSV/Excel export
sources.py        source plug-ins: Google Maps, OpenStreetMap, YellowPages
admin_panel.py    local web server for the admin panel (Python standard library only)
panel.html        the admin panel UI (plain HTML/CSS/JS, no CDN)
start_panel.bat   Windows: double-click to open the panel
run_example.bat   Windows: a sample command-line run
requirements.txt  playwright, requests, beautifulsoup4, phonenumbers, dnspython, openpyxl
```

## Responsible use

- **Scraping Google Maps and YellowPages is against their Terms of Service.** Use small volumes (a few searches a day, `--max` 30-60, `--slow 2`) and at your own risk. OpenStreetMap is the terms-friendly option.
- The tool **does not bypass** CAPTCHAs, "unusual traffic" pages or bot checks. If one appears, it stops. Wait a few hours and try again with fewer listings.
- Respect the Nominatim and Overpass usage policies (light use, one search at a time).
- Emails come only from public websites. If you contact businesses, follow your local rules: GDPR / PECR in the UK and EU, CAN-SPAM in the US (identify yourself, include an opt-out, honour it).
- Lead files contain business contact details. They are git-ignored here, so keep them off public repos.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Executable doesn't exist` | run `python -m playwright install chromium` |
| 0 results from Google Maps | try `--mode chrome` (or the Chrome option in the panel) to see what Google shows; consent pages are handled, "unusual traffic" pages stop the run |
| Port 8765 busy | `python admin_panel.py 8800` |
| Website / email columns empty | run without `--offline`; some sites block bots or load slowly |
| OpenStreetMap "could not find the place" | add the country, e.g. `Leeds, UK` |
| Google's layout changed | open an issue with a screenshot of the panel's live view |

## License

[MIT](LICENSE). Map data from OpenStreetMap is © OpenStreetMap contributors, available under the Open Database License.
