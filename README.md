<div align="center">

<img src="docs/images/banner.svg" alt="Google Maps scraper and lead generator: find local businesses, verify them, and score who needs a website" width="100%">

# Google Maps Scraper & Lead Generator (Free, Python, No API Key)

**Extract business leads from Google Maps** (name, phone, website, email, rating, reviews, address) to **CSV / Excel**,
**verify** every lead and **score** which businesses need a new website. Also scrapes **OpenStreetMap** and **YellowPages**.
Runs locally with **Python + Playwright**, with a **live admin panel** so you can watch the browser work.

[![GitHub stars](https://img.shields.io/github/stars/KING-OF-FLAME/maps-lead-extractor?style=social)](https://github.com/KING-OF-FLAME/maps-lead-extractor/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/KING-OF-FLAME/maps-lead-extractor?style=social)](https://github.com/KING-OF-FLAME/maps-lead-extractor/network/members)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-browser%20automation-2EAD33?logo=playwright&logoColor=white)
![No API key](https://img.shields.io/badge/API%20key-not%20needed-success)
![Cost](https://img.shields.io/badge/cost-free-brightgreen)
![Platform](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-supported-lightgrey)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-ff8a3d)](CONTRIBUTING.md)
![Last commit](https://img.shields.io/github/last-commit/KING-OF-FLAME/maps-lead-extractor)

[Quick start](#-quick-start-windows) · [Admin panel](#-admin-panel) · [Command line](#-command-line) · [Sources](#-sources) · [Verification](#-what-verified-means) · [Scoring](#-lead-score) · [FAQ](#-faq) · [Contributing](#-contributing)

⭐ **If this saves you time, star the repo.** It helps other freelancers and agencies find it.

</div>

---

## 📸 Screenshots

**A real run on Windows** (`dentist` in `London`, 30 listings, Google Maps):

<img src="docs/images/cli-run-london.png" alt="Terminal output of a real run: 30 London dental practices with phone numbers and websites, one marked NO WEBSITE" width="100%">

<sub>Each line is one business: position, name, phone, website. Listing 16 shows **NO WEBSITE**, which is exactly the kind of lead this tool is built to find. Then the verify step checks every website and email.</sub>

**The admin panel** (layout illustration with demo data):

<img src="docs/images/panel-layout.svg" alt="Illustration of the admin panel: search form, filters, live browser view with an orange box on the listing being read, progress, live log and scored results table" width="100%">

<sub>Illustration of the panel's layout. The businesses shown are made-up demo data, not a real search.</sub>

---

## 🎯 Who it's for

- 🧑‍💻 **Web designers and agencies** looking for local businesses with no website, a broken one or an outdated one
- 📈 **Digital marketers and SEO freelancers** building local prospect lists by niche and city
- 🤝 **Sales and B2B teams** who need verified phone numbers and public emails for outreach
- 🎓 **Students and researchers** studying local businesses with open data from OpenStreetMap

## 🆚 Why this tool

| | Manual copy-paste | Paid scraping APIs / data tools | **Maps Lead Extractor** |
|---|:---:|:---:|:---:|
| Cost | free, but slow | monthly fee or credits | **free, open source** |
| API key or account | no | yes | **no** |
| Runs on your own computer | yes | no, their servers | **yes** |
| Phone validation + MX email check | no | sometimes | **yes** |
| Scores who needs a website | no | rarely | **yes, 0-100 with reasons** |
| Watch the browser live | no | no | **yes, admin panel** |
| Extra open-data source | no | rarely | **OpenStreetMap built in** |

---

## ✨ Features

<table>
<tr>
<td width="33%" valign="top">

### 🗺️ 3 sources
Google Maps (worldwide), OpenStreetMap via the free Overpass API (worldwide, open data), YellowPages.com (USA). One common lead format for all.

</td>
<td width="33%" valign="top">

### 👀 Live browser view
See the page the scraper is on, the current URL and step, with an **orange outline** on the name, phone, website and address it is reading.

</td>
<td width="33%" valign="top">

### 🖥️ 4 run modes
Live view in the panel · a **real visible Chrome window** · background only · plain command line.

</td>
</tr>
<tr>
<td valign="top">

### ✅ Verification
Dedupe, phone validation (E.164, mobile vs landline), website health checks, public email from the site + **MX record** check.

</td>
<td valign="top">

### 🔥 Lead score
0-100 with **HOT / WARM / COLD** and a plain-English reason for every lead, ready to personalise outreach.

</td>
<td valign="top">

### 🎛️ Filters
Rating, reviews, website status, phone type, email / MX, label, verified only, hide closed, text search.

</td>
</tr>
<tr>
<td valign="top">

### 📤 Exports
CSV that opens cleanly in Excel, colour-coded `.xlsx`, filtered CSV from the panel, raw JSON backup.

</td>
<td valign="top">

### 🗂️ Past runs
Every run saved locally in `runs/`. Reopen, filter and download any time. **Stop** keeps what was collected.

</td>
<td valign="top">

### 🛡️ Polite by default
Random delays, a cap of 120 listings per run, and it **stops at bot checks** instead of trying to get past them.

</td>
</tr>
</table>

---

## ⚙️ How it works

```mermaid
flowchart LR
    A["🔎 Search<br/>niche + city"] --> B{"Source"}
    B -->|Google Maps| C["🎭 Playwright<br/>scroll results,<br/>open each listing"]
    B -->|YellowPages| D["🎭 Playwright<br/>read result pages"]
    B -->|OpenStreetMap| E["🌍 Overpass API<br/>no browser"]
    C --> F["📋 Common<br/>lead format"]
    D --> F
    E --> F
    F --> G["✅ Verify<br/>dedupe · phone ·<br/>website · email + MX"]
    G --> H["🔥 Score<br/>HOT / WARM / COLD"]
    H --> I["📤 CSV · Excel ·<br/>admin panel"]
```

<details>
<summary><b>Architecture</b> (click to open)</summary>

```mermaid
flowchart TB
    subgraph UI["Your browser · http://127.0.0.1:8765"]
        P["panel.html<br/>form · filters · live view · results"]
    end
    subgraph Local["Your computer"]
        S["admin_panel.py<br/>local web server (standard library)"]
        SRC["sources.py<br/>google_maps · osm · yellowpages"]
        CORE["maps_leads.py<br/>scraper · verify · score · export"]
        R[("runs/<br/>meta · results · CSV · Excel · log")]
        CLI["Command line<br/>python maps_leads.py ..."]
    end
    W["Websites of the businesses"]
    G["Google Maps / YellowPages"]
    O["Nominatim + Overpass API"]

    P <-->|"start · stop · state · frames"| S
    S --> SRC
    CLI --> SRC
    SRC --> CORE
    SRC -->|Playwright| G
    SRC -->|HTTPS| O
    CORE -->|"website + email checks"| W
    S --> R
```

</details>

---

## 🚀 Quick start (Windows)

> **You need:** Python 3.10 or newer. Nothing else to buy or sign up for.

**1.** Install Python from [python.org](https://www.python.org/downloads/) and tick **"Add Python to PATH"**.

**2.** Get the code: green **Code** button → **Download ZIP**, then unzip. Or:

```bash
git clone https://github.com/KING-OF-FLAME/maps-lead-extractor.git
cd maps-lead-extractor
```

**3.** Install once (in the folder, type `cmd` in the address bar to open a terminal):

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

**4.** Double-click **`start_panel.bat`**. The admin panel opens in your browser. 🎉

<details>
<summary>macOS / Linux</summary>

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
python3 admin_panel.py
```

</details>

---

## 🖥️ Admin panel

| Area | What you get |
|---|---|
| **New search** | source, niche, location, country (for phone checks), max listings, speed, website/email checks on/off, fast mode |
| **How to watch it** | 👁️ *Live view in the panel* (hidden browser, frames streamed to the panel) · 🪟 *Real Chrome window + live view* (your installed Google Chrome, else Playwright's Chromium) · 🌙 *Background only* (lightest) |
| **What it's doing** | current step, progress bar (e.g. 12 / 30), current page URL, a **Just picked up** card with the last lead |
| **Live log** | every step, phones, websites and emails highlighted, **NO WEBSITE** in red |
| **Filters** | min/max rating, min/max reviews, website (none / social only / weak / has one), valid or mobile phone, email / MX email, HOT·WARM·COLD, verified only, hide closed, search |
| **Results** | sortable table · Download filtered CSV · full CSV · Excel |
| **Past runs** | every run saved in `runs/`, click to reopen |

> 🔒 The panel listens on `127.0.0.1` only, so other devices on your network can't reach it. Need another port? `python admin_panel.py 8800`

---

## ⌨️ Command line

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

# Re-run the checks on an earlier scrape, no browser needed
python maps_leads.py verify leads_google_maps_dentist_in_pune_20261201_1430_raw.json --country IN
```

<details>
<summary><b>All options</b></summary>

| Option | Meaning |
|---|---|
| `--location`, `-l` | city or area |
| `--max`, `-m` | listings to collect (default 30, capped at 120) |
| `--country`, `-c` | 2-letter country for phone validation: `IN`, `GB`, `US`, `AU`, `AE` ... |
| `--source`, `-s` | `google_maps` (default), `osm`, `yellowpages` |
| `--mode` | `headless` (default, hidden) or `chrome` (real visible window) · `--headful` = `--mode chrome` |
| `--fast` | Google Maps only: don't open each listing (fewer requests, short address) |
| `--slow 2` | multiply every delay |
| `--xlsx` | also write a colour-coded Excel file |
| `--no-verify` / `--offline` | skip website checks / check phones only |
| `--only-prospects` | keep only verified HOT and WARM leads |
| `--out`, `-o` | output CSV path |

</details>

---

## 🌍 Sources

| | Source | Coverage | How | You get | Notes |
|---|---|---|---|---|---|
| 🟠 | **Google Maps** | worldwide | Playwright | name, category, address, phone, website, rating, reviews, WhatsApp, closed status | richest data · Google's Terms of Service do not allow scraping |
| 🟢 | **OpenStreetMap** | worldwide | Nominatim + Overpass API | name, address, phone, website, email (sometimes), opening hours | open data (ODbL), credit **© OpenStreetMap contributors** · no ratings · fewer phones |
| 🟡 | **YellowPages.com** | USA | Playwright | name, categories, address, phone, website, rating, review count, years in business | use a location like `Austin, TX` · their terms do not allow scraping |

<details>
<summary>OpenStreetMap niche words</summary>

`dentist` · `doctor` · `clinic` · `hospital` · `pharmacy` · `physio` · `vet` · `restaurant` · `cafe` · `bar` · `pub` · `bakery` · `gym` · `yoga` · `salon` · `barber` · `beauty` · `spa` · `hotel` · `lawyer` · `solicitor` · `accountant` · `real estate` · `insurance` · `plumber` · `electrician` · `carpenter` · `roofer` · `photographer` · `mechanic` · `car dealer` · `florist` · `optician` · `school` · `driving school` · `jeweller` · `furniture` · `boutique`

Any other word is matched against business names.

</details>

**Checked and not included** (they block automated browsers or hide contacts behind a login): Yell.com · Justdial · IndiaMART.
Adding a source is one function in `sources.py` that returns rows in the common format.

---

## ✅ What "verified" means

| # | Check | What it does |
|---|---|---|
| 1 | 🧹 **Duplicates** | same place, or same name + address, removed. Branches sharing one phone are kept |
| 2 | 📞 **Phone** | parsed with Google's libphonenumber (`phonenumbers`), valid for the country, E.164 format, mobile or landline |
| 3 | 🚫 **Closed** | "permanently / temporarily closed" flagged and never marked verified |
| 4 | 🌐 **Website** | loads or down, status code, HTTPS, mobile viewport, copyright year, load time, platform (WordPress, Wix ...), parked or "coming soon", Facebook / directory page instead of a real site, free builder site |
| 5 | ✉️ **Email** | homepage + up to 3 contact/about pages (mailto, Cloudflare-protected emails, `name [at] domain [dot] com`), then the email domain's **MX record**. No email is ever sent |

> `verified = yes` when the business is open **and** has a valid phone **or** an email whose domain has a mail server.

---

## 🔥 Lead score

<img src="docs/images/score-scale.svg" alt="Score scale: COLD 0-34, WARM 35-59, HOT 60-100" width="100%">

<table>
<tr><th>Website signals</th><th>Points</th><th>Reachability signals</th><th>Points</th></tr>
<tr><td>❌ No website</td><td><b>+50</b></td><td>📞 Valid phone</td><td><b>+10</b></td></tr>
<tr><td>📘 Only a social / directory page</td><td><b>+45</b></td><td>✉️ Email with a working mail server</td><td><b>+10</b></td></tr>
<tr><td>💥 Website down, broken or parked</td><td><b>+40</b></td><td>⭐ Active business (20+ reviews)</td><td><b>+5</b></td></tr>
<tr><td>🧱 Free builder site</td><td><b>+15</b></td><td></td><td></td></tr>
<tr><td>📱 Not mobile-friendly</td><td><b>+15</b></td><td></td><td></td></tr>
<tr><td>🔓 No HTTPS</td><td><b>+12</b></td><td></td><td></td></tr>
<tr><td>🕰️ Looks outdated (copyright 3+ years old)</td><td><b>+10</b></td><td></td><td></td></tr>
<tr><td>📄 Nearly empty page</td><td><b>+8</b></td><td></td><td></td></tr>
<tr><td>🐢 Slow (over 4 s)</td><td><b>+5</b></td><td></td><td></td></tr>
</table>

Capped at 100. The `score_reasons` column explains every score, e.g. *"no https; not mobile friendly; looks outdated; valid phone"*.

---

## 📊 Output columns

<details>
<summary><b>See all columns</b></summary>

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

</details>

---

## 📁 Project structure

```
maps-lead-extractor/
├── maps_leads.py      # CLI · Google Maps scraper · verification · scoring · CSV/Excel export
├── sources.py         # source plug-ins: Google Maps, OpenStreetMap, YellowPages
├── admin_panel.py     # local web server for the panel (Python standard library only)
├── panel.html         # the panel UI (plain HTML/CSS/JS, no CDN)
├── start_panel.bat    # Windows: double-click to open the panel
├── run_example.bat    # Windows: sample command-line run
├── requirements.txt   # playwright · requests · beautifulsoup4 · phonenumbers · dnspython · openpyxl
├── docs/images/       # README graphics, screenshots, social preview
├── .github/           # issue and pull request templates
├── CONTRIBUTING.md · CODE_OF_CONDUCT.md · SECURITY.md · CHANGELOG.md
└── LICENSE            # MIT
```

---

## ⚖️ Responsible use

> [!WARNING]
> **Scraping Google Maps and YellowPages is against their Terms of Service.** Keep volume small (a few searches a day, `--max` 30-60, `--slow 2`) and use it at your own risk. OpenStreetMap is the terms-friendly option.

- 🛑 The tool **does not bypass** CAPTCHAs, "unusual traffic" pages or bot checks. If one appears, it stops. Wait a few hours and try again with fewer listings.
- 🌍 Respect the Nominatim and Overpass usage policies: light use, one search at a time.
- ✉️ Emails come only from public websites. If you contact businesses, follow your local rules: GDPR / PECR in the UK and EU, CAN-SPAM in the US (identify yourself, include an opt-out, honour it).
- 🔐 Lead files contain business contact details. They are git-ignored here, so keep them off public repos.

---

## 🛠️ Troubleshooting

<details>
<summary><b>Common problems and fixes</b></summary>

| Problem | Fix |
|---|---|
| `Executable doesn't exist` | run `python -m playwright install chromium` |
| 0 results from Google Maps | try the **Real Chrome window** mode to see what Google shows. Consent pages are handled; "unusual traffic" pages stop the run |
| Port 8765 busy | `python admin_panel.py 8800` |
| Website / email columns empty | run without `--offline`; some sites block bots or load slowly |
| OpenStreetMap "could not find the place" | add the country, e.g. `Leeds, UK` |
| Google's layout changed | open an issue with a screenshot of the panel's live view |

</details>

---

## 🗺️ Roadmap

- [x] Google Maps scraper with verification and scoring
- [x] Admin panel with live browser view and filters
- [x] OpenStreetMap and YellowPages sources
- [ ] More no-login sources
- [ ] Real panel screenshots and a demo GIF
- [ ] Docker image and a one-file Windows release
- [ ] Optional scheduled runs

---

## ❓ FAQ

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

Google Maps listings rarely show emails, so the tool visits each business website (homepage and up to 3 contact or about pages), collects public emails and checks that the email domain has a mail server (MX record). It never sends an email.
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

Google's Terms of Service do not allow scraping, and the rules on using contact data differ by country (GDPR, PECR, CAN-SPAM and others). Use small volumes at your own risk and follow your local rules. OpenStreetMap is the terms-friendly option. See <a href="#️-responsible-use">Responsible use</a>.
</details>

<details>
<summary><b>Will it get past CAPTCHAs?</b></summary>

No, on purpose. If Google shows a bot check or an "unusual traffic" page, the run stops and keeps what it collected.
</details>

<details>
<summary><b>Does it work on Mac and Linux?</b></summary>

Yes. The <code>.bat</code> files are a Windows shortcut; on macOS or Linux run <code>python3 admin_panel.py</code>.
</details>

---

## 🤝 Contributing

Contributions are welcome: new no-login sources, better selectors when a site changes its layout, translations, docs and bug fixes.

1. **Fork** the repo and create a branch: `git checkout -b feature/my-source`
2. Make your change and test it with a small run (`--max 10`)
3. Open a **pull request** describing what changed

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Good places to start: issues labelled `good first issue`, or adding a source in `sources.py`.

## ⭐ Star history

<a href="https://star-history.com/#KING-OF-FLAME/maps-lead-extractor&Date">
  <img src="https://api.star-history.com/svg?repos=KING-OF-FLAME/maps-lead-extractor&type=Date" alt="Star history chart" width="600">
</a>

---

## 👤 Creator & Maintainer

<table>
<tr>
<td width="110" align="center">
<img src="https://github.com/KING-OF-FLAME.png" width="90" alt="Yash Raj" style="border-radius:50%">
</td>
<td>

**Yash Raj**
Creator & maintainer of Maps Lead Extractor

[![GitHub](https://img.shields.io/badge/GitHub-KING--OF--FLAME-181717?logo=github)](https://github.com/KING-OF-FLAME)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-yash--developer-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/yash-developer/)

Found a bug or want a new source? [Open an issue](https://github.com/KING-OF-FLAME/maps-lead-extractor/issues). If this project helps you, please give it a ⭐.

</td>
</tr>
</table>

---

## 📄 License

Released under the [MIT License](LICENSE). Map data from OpenStreetMap is © OpenStreetMap contributors, available under the Open Database License.
