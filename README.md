<div align="center">

<img src="docs/images/banner.svg" alt="Google Maps Lead Scraper: find local businesses, verify them, and score who needs a website" width="100%">

# Google Maps Lead Scraper

**Free, open-source Google Maps scraper for lead generation. Extract business names, phone numbers, websites, emails and ratings to CSV or Excel, verify every lead, and score which businesses need a new website. No API key. Runs on your own computer.**

[![GitHub stars](https://img.shields.io/github/stars/KING-OF-FLAME/google-maps-lead-scraper?style=flat&logo=github)](https://github.com/KING-OF-FLAME/google-maps-lead-scraper/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/KING-OF-FLAME/google-maps-lead-scraper?style=flat&logo=github)](https://github.com/KING-OF-FLAME/google-maps-lead-scraper/network/members)
[![Last commit](https://img.shields.io/github/last-commit/KING-OF-FLAME/google-maps-lead-scraper)](https://github.com/KING-OF-FLAME/google-maps-lead-scraper/commits/main)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-browser%20automation-2EAD33?logo=playwright&logoColor=white)
![Runs locally](https://img.shields.io/badge/runs-100%25%20locally-success)
![No API key](https://img.shields.io/badge/API%20key-not%20needed-success)

<sub>Last verified working: 1 December 2026, Windows, Google Maps, <code>dentist</code> in London, 30 listings.</sub>

</div>

| I want to... | Start here |
|---|---|
| Find businesses with no website or a weak one | [Quick start](#quick-start), then sort by **HOT** leads |
| Watch the browser collect data live | [Admin panel](#admin-panel) |
| Script it from the terminal | [Command line](#command-line) |
| Use open data instead of Google Maps | [Sources](#sources) (`--source osm`) |
| Let an AI coding agent run it for me | [Use it with an AI agent](#use-it-with-an-ai-agent) |

<img src="docs/images/cli-run-london.png" alt="Terminal output of a real run: 30 London dental practices with phone numbers and websites, one marked NO WEBSITE" width="100%">

<sub>A real run: one line per business with name, phone and website. Listing 16 shows <b>NO WEBSITE</b>, the kind of lead this tool is built to find. The verify step then checks every website and email.</sub>

---

## Contents

- [Quick start](#quick-start)
- [Use it with an AI agent](#use-it-with-an-ai-agent)
- [What you get](#what-you-get)
- [Example output](#example-output)
- [How it works](#how-it-works)
- [Admin panel](#admin-panel)
- [Command line](#command-line)
- [Sources](#sources)
- [What "verified" means](#what-verified-means)
- [Lead score](#lead-score)
- [Output columns](#output-columns)
- [Honest limits](#honest-limits)
- [How it compares](#how-it-compares)
- [FAQ](#faq)
- [Responsible use](#responsible-use)
- [Contributing](#contributing)
- [Support the project](#support-the-project)
- [Creator and maintainer](#creator-and-maintainer)
- [License](#license)

---

## Quick start

You need Python 3.10 or newer. Nothing to buy and no account to create.

```bash
git clone https://github.com/KING-OF-FLAME/google-maps-lead-scraper.git
cd google-maps-lead-scraper
pip install -r requirements.txt
python -m playwright install chromium
```

Then open the admin panel:

```bash
python admin_panel.py
```

On Windows you can double-click **`start_panel.bat`** instead. The panel opens at `http://127.0.0.1:8765`.

Prefer the terminal? One command gives you a CSV:

```bash
python maps_leads.py "dentist" --location "Pune" --max 30
```

<details>
<summary>macOS and Linux</summary>

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
python3 admin_panel.py
```

</details>

<details>
<summary>Port 8765 already in use</summary>

```bash
python admin_panel.py 8800
```

</details>

---

## Use it with an AI agent

Open the folder in Claude Code, Codex, Cursor or any coding agent and ask in plain language, for example:

> Install the requirements, then use `maps_leads.py` to find 30 cafes in Leeds, UK with no website or a weak one. Save Excel too and show me the HOT leads.

The agent can read this README and the `--help` output to pick the right flags.

---

## What you get

| | |
|---|---|
| **Three sources** | Google Maps (worldwide), OpenStreetMap through the free Overpass API (worldwide, open data), YellowPages.com (USA). One common lead format for all. |
| **Live browser view** | The panel shows the page being read, the current URL and step, with an orange outline on the name, phone, website and address being extracted. |
| **Four run modes** | Live view in the panel, a real visible Chrome window, background only, or plain command line. |
| **Verification** | Dedupe, phone validation (E.164, mobile or landline), website health checks, public email extraction and an MX record check. |
| **Lead score** | 0 to 100 with HOT, WARM or COLD and a plain-English reason for every lead, ready for personalised outreach. |
| **Filters** | Rating, reviews, website status, phone type, email and MX, label, verified only, hide closed, text search. |
| **Exports** | CSV that opens cleanly in Excel, colour-coded `.xlsx`, filtered CSV from the panel, raw JSON backup. |
| **Past runs** | Every run is saved in `runs/`. Reopen, filter and download any time. Stopping a run keeps what was collected. |
| **Polite by default** | Random delays, a cap of 120 listings per run, and it stops at bot checks instead of trying to get past them. |

---

## Example output

<sub>Illustrative rows with made-up businesses, to show the format.</sub>

| lead_label | score | name | phone_e164 | website | site_kind | email_best | score_reasons |
|---|---|---|---|---|---|---|---|
| HOT | 65 | Sunrise Dental Care | +912012345678 | | none | | no website; valid phone; active (20+ reviews) |
| HOT | 60 | City Smile Clinic | +912087654321 | facebook.com/citysmile | social_or_directory | | only a social/directory page; valid phone; active (20+ reviews) |
| WARM | 57 | Bright Teeth Studio | +912011223344 | brightteeth.example | own_domain | info@brightteeth.example | no https; not mobile friendly; looks outdated; valid phone; email with live mail server |
| COLD | 20 | Prime Dental Hospital | +912099887766 | primedental.example | own_domain | contact@primedental.example | valid phone; email with live mail server |

The panel shows the same data in a sortable table. See [Output columns](#output-columns) for every field.

<img src="docs/images/panel-layout.svg" alt="Illustration of the admin panel: search form, filters, live browser view, progress, live log and scored results table" width="100%">

<sub>Layout illustration of the admin panel with demo data, not a real search.</sub>

---

## How it works

```mermaid
flowchart LR
    A["Search<br/>niche + city"] --> B{"Source"}
    B -->|Google Maps| C["Playwright<br/>scroll results,<br/>open each listing"]
    B -->|YellowPages| D["Playwright<br/>read result pages"]
    B -->|OpenStreetMap| E["Overpass API<br/>no browser"]
    C --> F["Common<br/>lead format"]
    D --> F
    E --> F
    F --> G["Verify<br/>dedupe, phone,<br/>website, email + MX"]
    G --> H["Score<br/>HOT / WARM / COLD"]
    H --> I["CSV, Excel,<br/>admin panel"]
```

<details>
<summary><b>Architecture</b></summary>

```mermaid
flowchart TB
    subgraph UI["Your browser at http://127.0.0.1:8765"]
        P["panel.html<br/>form, filters, live view, results"]
    end
    subgraph Local["Your computer"]
        S["admin_panel.py<br/>local web server (standard library)"]
        SRC["sources.py<br/>google_maps, osm, yellowpages"]
        CORE["maps_leads.py<br/>scraper, verify, score, export"]
        R[("runs/<br/>meta, results, CSV, Excel, log")]
        CLI["Command line<br/>python maps_leads.py ..."]
    end
    W["Business websites"]
    G["Google Maps / YellowPages"]
    O["Nominatim + Overpass API"]

    P <-->|"start, stop, state, frames"| S
    S --> SRC
    CLI --> SRC
    SRC --> CORE
    SRC -->|Playwright| G
    SRC -->|HTTPS| O
    CORE -->|"website and email checks"| W
    S --> R
```

</details>

---

## Admin panel

| Area | What you get |
|---|---|
| **New search** | Source, niche, location, country (for phone checks), max listings, speed, website and email checks on or off, fast mode |
| **How to watch it** | *Live view in the panel* (hidden browser, frames streamed to the panel), *Real Chrome window + live view* (your installed Google Chrome, else Playwright's Chromium), *Background only* (lightest) |
| **What it's doing** | Current step, progress bar (for example 12 / 30), current page URL, and a card with the last lead picked up |
| **Live log** | Every step, with phones, websites and emails highlighted and **NO WEBSITE** in red |
| **Filters** | Min and max rating, min and max reviews, website (none, social only, weak, has one), valid or mobile phone, email or MX email, HOT, WARM or COLD, verified only, hide closed, search |
| **Results** | Sortable table, filtered CSV, full CSV, Excel |
| **Past runs** | Every run saved in `runs/`, click to reopen |

The panel listens on `127.0.0.1` only, so other devices on your network cannot reach it.

---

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

# Only verified HOT and WARM prospects, slower and gentler
python maps_leads.py "salon" --location "London" --country GB --only-prospects --slow 2

# Re-run the checks on an earlier scrape, no browser needed
python maps_leads.py verify leads_google_maps_dentist_in_pune_20261201_1430_raw.json --country IN
```

<details>
<summary><b>All options</b></summary>

| Option | Meaning |
|---|---|
| `--location`, `-l` | City or area |
| `--max`, `-m` | Listings to collect (default 30, capped at 120) |
| `--country`, `-c` | Two-letter country for phone validation: `IN`, `GB`, `US`, `AU`, `AE` ... |
| `--source`, `-s` | `google_maps` (default), `osm`, `yellowpages` |
| `--mode` | `headless` (default, hidden) or `chrome` (real visible window). `--headful` is the same as `--mode chrome` |
| `--fast` | Google Maps only: don't open each listing (fewer requests, short address) |
| `--slow 2` | Multiply every delay |
| `--xlsx` | Also write a colour-coded Excel file |
| `--no-verify` / `--offline` | Skip website checks / check phones only |
| `--only-prospects` | Keep only verified HOT and WARM leads |
| `--out`, `-o` | Output CSV path |

</details>

---

## Sources

| Source | Coverage | How | Data | Notes |
|---|---|---|---|---|
| **Google Maps** | Worldwide | Playwright | Name, category, address, phone, website, rating, reviews, WhatsApp, closed status | Richest data. Google's Terms of Service do not allow scraping |
| **OpenStreetMap** | Worldwide | Nominatim + Overpass API | Name, address, phone, website, email (sometimes), opening hours | Open data (ODbL), credit © OpenStreetMap contributors. No ratings, fewer phones |
| **YellowPages.com** | USA | Playwright | Name, categories, address, phone, website, rating, review count, years in business | Use a location like `Austin, TX`. Their terms do not allow scraping |

<details>
<summary>OpenStreetMap niche words</summary>

`dentist`, `doctor`, `clinic`, `hospital`, `pharmacy`, `physio`, `vet`, `restaurant`, `cafe`, `bar`, `pub`, `bakery`, `gym`, `yoga`, `salon`, `barber`, `beauty`, `spa`, `hotel`, `lawyer`, `solicitor`, `accountant`, `real estate`, `insurance`, `plumber`, `electrician`, `carpenter`, `roofer`, `photographer`, `mechanic`, `car dealer`, `florist`, `optician`, `school`, `driving school`, `jeweller`, `furniture`, `boutique`

Any other word is matched against business names.

</details>

Checked and not included, because they block automated browsers or hide contacts behind a login: Yell.com, Justdial, IndiaMART. Adding a source is one function in `sources.py` that returns rows in the common format.

---

## What "verified" means

| Check | What it does |
|---|---|
| **Duplicates** | Same place, or same name and address, removed. Branches sharing one phone are kept |
| **Phone** | Parsed with Google's libphonenumber (`phonenumbers`), valid for the country, E.164 format, mobile or landline |
| **Closed** | "Permanently" or "temporarily closed" flagged and never marked verified |
| **Website** | Loads or down, status code, HTTPS, mobile viewport, copyright year, load time, platform (WordPress, Wix ...), parked or "coming soon", social or directory page instead of a real site, free builder site |
| **Email** | Homepage plus up to 3 contact or about pages (mailto, Cloudflare-protected emails, `name [at] domain [dot] com`), then the email domain's MX record. No email is ever sent |

`verified = yes` when the business is open **and** has a valid phone **or** an email whose domain has a mail server.

---

## Lead score

<img src="docs/images/score-scale.svg" alt="Score scale: COLD 0-34, WARM 35-59, HOT 60-100" width="100%">

| Website signal | Points | Reachability signal | Points |
|---|---|---|---|
| No website | **+50** | Valid phone | **+10** |
| Only a social or directory page | **+45** | Email with a working mail server | **+10** |
| Website down, broken or parked | **+40** | Active business (20+ reviews) | **+5** |
| Free builder site | **+15** | | |
| Not mobile-friendly | **+15** | | |
| No HTTPS | **+12** | | |
| Looks outdated (copyright 3+ years old) | **+10** | | |
| Nearly empty page | **+8** | | |
| Slow (over 4 s) | **+5** | | |

Capped at 100. The `score_reasons` column explains every score, for example *"no https; not mobile friendly; looks outdated; valid phone"*.

---

## Output columns

<details>
<summary><b>All columns</b></summary>

| Column | Meaning |
|---|---|
| `lead_label`, `score`, `score_reasons` | HOT, WARM or COLD, 0-100, and why |
| `verified`, `verified_reasons` | Yes or no, and which checks passed |
| `name`, `category`, `address`, `rating`, `reviews`, `hours_note`, `closed` | From the source |
| `phone`, `phone_e164`, `phone_valid`, `phone_type`, `whatsapp` | Phone as shown, normalised, valid, mobile or landline |
| `website`, `site_kind` | `none`, `social_or_directory`, `free_builder`, `own_domain` |
| `site_status`, `site_https`, `site_mobile_ready`, `site_copyright_year`, `site_load_ms`, `site_platform`, `site_issues`, `site_title`, `site_final_url` | Website checks |
| `email_best`, `emails`, `email_mx`, `email_matches_site` | Best public email, all found, MX check, same domain as the site |
| `maps_url`, `place_id`, `plus_code`, `source`, `years_in_business` | Links and ids |

</details>

---

## Honest limits

- **Bot checks stop the run.** The tool does not solve CAPTCHAs or get past "unusual traffic" pages. Keep runs small and slow.
- **Layouts change.** Google Maps and YellowPages update their pages from time to time, and selectors may need a fix. Open an issue with a screenshot if a run returns nothing.
- **120 listings per run.** This is a deliberate cap. Run several smaller searches (by area) for more.
- **Emails depend on websites.** Businesses without a website, or with a site that blocks bots, will have no email.
- **OpenStreetMap is thinner.** It has no ratings and fewer phone numbers than Google Maps, but it is open data.
- **YellowPages is USA only.**

---

## How it compares

| | Manual copy-paste | Paid scraping APIs and data tools | **Google Maps Lead Scraper** |
|---|---|---|---|
| Cost | Free, but slow | Monthly fee or credits | **Free, open source** |
| API key or account | No | Yes | **No** |
| Runs on your own computer | Yes | No, their servers | **Yes** |
| Phone validation and MX email check | No | Sometimes | **Yes** |
| Scores who needs a website | No | Rarely | **Yes, 0-100 with reasons** |
| Watch the browser live | No | No | **Yes, admin panel** |
| Open-data source built in | No | Rarely | **Yes, OpenStreetMap** |

---

## FAQ

<details>
<summary><b>Is this Google Maps scraper free?</b></summary>

Yes. It is open source under the MIT license, with no paid plan, credits or sign-up. You only need Python.
</details>

<details>
<summary><b>Do I need a Google Maps API key?</b></summary>

No. It reads the public Google Maps website with Playwright, like a person scrolling the results. The OpenStreetMap source uses the free Overpass API, which also needs no key.
</details>

<details>
<summary><b>Can it extract emails from Google Maps?</b></summary>

Google Maps listings rarely show emails, so the tool visits each business website (homepage and up to 3 contact or about pages), collects public emails and checks that the email domain has a mail server. It never sends an email.
</details>

<details>
<summary><b>How many leads can I get per search?</b></summary>

Up to 120 listings per run, 30 by default. Smaller runs with <code>--slow 2</code> are gentler and less likely to hit a bot check.
</details>

<details>
<summary><b>Which countries does it work in?</b></summary>

Google Maps and OpenStreetMap work worldwide. YellowPages covers the USA. Set <code>--country</code> (IN, GB, US, AU, AE ...) so phone numbers are validated for the right country.
</details>

<details>
<summary><b>Is scraping Google Maps legal?</b></summary>

Google's Terms of Service do not allow scraping, and the rules on using contact data differ by country (GDPR, PECR, CAN-SPAM and others). Use small volumes at your own risk and follow your local rules. OpenStreetMap is the terms-friendly option. See <a href="#responsible-use">Responsible use</a>.
</details>

<details>
<summary><b>Will it get past CAPTCHAs?</b></summary>

No, on purpose. If Google shows a bot check or an "unusual traffic" page, the run stops and keeps what it collected.
</details>

<details>
<summary><b>Does it work on macOS and Linux?</b></summary>

Yes. The <code>.bat</code> files are a Windows shortcut. On macOS or Linux run <code>python3 admin_panel.py</code>.
</details>

<details>
<summary><b>The panel shows 0 results. What now?</b></summary>

Try the <b>Real Chrome window</b> mode to see what Google shows. Consent pages are handled; "unusual traffic" pages stop the run. Wait a few hours and try again with fewer listings.
</details>

---

## Responsible use

> [!WARNING]
> Scraping Google Maps and YellowPages is against their Terms of Service. Keep volume small (a few searches a day, `--max` 30-60, `--slow 2`) and use it at your own risk. OpenStreetMap is the terms-friendly option.

- Respect the Nominatim and Overpass usage policies: light use, one search at a time.
- Emails come only from public websites. If you contact businesses, follow your local rules: GDPR and PECR in the UK and EU, CAN-SPAM in the US (identify yourself, include an opt-out, honour it).
- Lead files contain business contact details. They are git-ignored here, so keep them off public repos.

---

## Project structure

```
google-maps-lead-scraper/
├── maps_leads.py      # CLI, Google Maps scraper, verification, scoring, CSV/Excel export
├── sources.py         # source plug-ins: Google Maps, OpenStreetMap, YellowPages
├── admin_panel.py     # local web server for the panel (Python standard library only)
├── panel.html         # panel UI (plain HTML/CSS/JS, no CDN)
├── start_panel.bat    # Windows: double-click to open the panel
├── run_example.bat    # Windows: sample command-line run
├── requirements.txt   # playwright, requests, beautifulsoup4, phonenumbers, dnspython, openpyxl
├── docs/images/       # README graphics, screenshots, social preview
└── .github/           # issue and pull request templates
```

## Roadmap

- [x] Google Maps scraper with verification and scoring
- [x] Admin panel with live browser view and filters
- [x] OpenStreetMap and YellowPages sources
- [ ] Real panel screenshots and a demo GIF
- [ ] More no-login sources
- [ ] Docker image and a one-file Windows release
- [ ] Optional scheduled runs

---

## Contributing

Contributions are welcome: new no-login sources, selector fixes when a site changes its layout, translations, docs and bug fixes.

1. Fork the repo and create a branch: `git checkout -b feature/my-source`
2. Make your change and test it with a small run (`--max 10`)
3. Open a pull request describing what changed and how you tested it

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md) first. Found a bug? [Open an issue](https://github.com/KING-OF-FLAME/google-maps-lead-scraper/issues/new/choose).

## Support the project

If this tool saves you time:

- **Star the repo.** It is the main way other freelancers and agencies find it.
- **Share it** with someone who sells websites or does local marketing.
- **Report what breaks** so it keeps working when Google changes its layout.

## Star history

<a href="https://star-history.com/#KING-OF-FLAME/google-maps-lead-scraper&Date">
  <img src="https://api.star-history.com/svg?repos=KING-OF-FLAME/google-maps-lead-scraper&type=Date" alt="Star history chart" width="600">
</a>

---

## Creator and maintainer

<table>
<tr>
<td width="110" align="center">
<img src="https://github.com/KING-OF-FLAME.png" width="90" alt="Yash Raj">
</td>
<td>

**Yash Raj**, creator and maintainer of Google Maps Lead Scraper

[![GitHub](https://img.shields.io/badge/GitHub-KING--OF--FLAME-181717?logo=github)](https://github.com/KING-OF-FLAME)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-yash--developer-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/yash-developer/)

</td>
</tr>
</table>

## License

Released under the [MIT License](LICENSE). Map data from OpenStreetMap is © OpenStreetMap contributors, available under the Open Database License.
