# Contributing to Google Maps Lead Scraper

Thanks for helping. Bug reports, new sources, selector fixes, docs and translations are all welcome.

## Ways to help

- **Report a bug:** open an issue with the command you ran, what you expected, and a screenshot of the panel's live view if a page looked different.
- **Fix a broken selector:** Google Maps and YellowPages change their layout from time to time. Selectors live in `maps_leads.py` (Google Maps) and `sources.py` (YellowPages).
- **Add a source:** write one function in `sources.py` that returns rows in the common format (see `COLUMNS` in `maps_leads.py`) and register it in `SOURCES`. Only add sites that work without a login and without getting past bot checks.
- **Improve docs:** clearer steps, more examples, translations of the README.

## Development setup

```bash
git clone https://github.com/<your-username>/google-maps-lead-scraper.git
cd google-maps-lead-scraper
python -m pip install -r requirements.txt
python -m playwright install chromium
python admin_panel.py
```

## Before you open a pull request

1. Keep the change focused on one thing.
2. Test with a small run, for example `python maps_leads.py "cafe" --location "Leeds" --country GB --max 10`.
3. Check the code still compiles: `python -m py_compile maps_leads.py sources.py admin_panel.py`
4. Never commit lead files (`*.csv`, `*.xlsx`, `*_raw.json`) or the `runs/` folder. They hold business contact details and are git-ignored.
5. Describe what changed and how you tested it in the pull request.

## Ground rules

- The tool must stay polite: no CAPTCHA solving, no bot-check bypass, no proxy rotation to dodge limits.
- No API keys, tokens or personal data in code, issues or screenshots.
- Be kind. See the [Code of Conduct](CODE_OF_CONDUCT.md).
