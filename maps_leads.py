#!/usr/bin/env python3
"""
Google Maps Lead Scraper - free Google Maps lead scraper + verifier.

Two stages:
  1. scrape  : opens Google Maps in a real Chromium (Playwright), searches,
               scrolls the results, reads each listing.
  2. verify  : dedupes, validates phone numbers, checks each website
               (loads? HTTPS? mobile-ready? old?), finds a public email on the
               site and checks the email domain has MX records. Scores each
               lead for "how badly do they need a new website".

No paid API, no API key, no AI model needed.

Usage examples:
  python maps_leads.py "dentist" --location "Pune" --max 40
  python maps_leads.py "dentist" --location "London" --country GB --max 30 --xlsx
  python maps_leads.py verify leads_raw.json --country IN      (re-run checks only)

Note: scraping Google Maps is against Google's Terms of Service. Keep volume
modest (a few searches a day, small --max) and use it at your own risk.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import html
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote, quote_plus

# --------------------------------------------------------------------------
# Optional imports (each one degrades gracefully)
# --------------------------------------------------------------------------
try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

try:
    import phonenumbers
except ImportError:  # pragma: no cover
    phonenumbers = None

try:
    import dns.resolver as dns_resolver
except ImportError:  # pragma: no cover
    dns_resolver = None

try:
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover
    BeautifulSoup = None


THIS_YEAR = dt.date.today().year
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# Hosts that are NOT a real business website (social pages, directories, link-in-bio)
SOCIAL_OR_DIRECTORY = (
    "facebook.com", "fb.com", "instagram.com", "linktr.ee", "linkin.bio",
    "wa.me", "whatsapp.com", "api.whatsapp.com", "twitter.com", "x.com",
    "youtube.com", "linkedin.com", "justdial.com", "practo.com", "sulekha.com",
    "indiamart.com", "yelp.", "tripadvisor.", "zomato.com", "swiggy.com",
    "lybrate.com", "nhs.uk", "doctoralia", "booking.setmore.com",
    "calendly.com", "g.page", "goo.gl", "maps.app.goo.gl", "yellowpages.com", "yelp.com",
)
# Free / template builders: site exists but is usually weak and easy to upsell
BUILDER_SUBDOMAINS = (
    "business.site", "wixsite.com", "weebly.com", "blogspot.", "wordpress.com",
    "godaddysites.com", "sites.google.com", "squarespace.com", "webflow.io",
    "getmy.clinic", "jimdosite.com", "site123.me", "carrd.co", "mystrikingly.com",
    "dorik.io", "framer.website", "netlify.app", "vercel.app", "github.io", "localsearch.com",
    "hibu.com", "yolasite.com",
)
JUNK_EMAIL_PARTS = (
    "example.", "domain.com", "yourdomain", "email.com", "sentry", "wixpress",
    "@2x", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", "u00", "noreply",
    "no-reply", "donotreply", "test@", "user@", "name@", "@sentry", "godaddy.com",
    "schema.org", "w3.org",
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,24}")
CONTACT_HINTS = ("contact", "about", "reach", "appointment", "book", "enquir", "inquir", "location")


class Hooks:
    """Optional callbacks so a UI (admin_panel.py) can follow a run live.
    The CLI uses the default no-op version."""

    def log(self, msg: str) -> None: ...
    def progress(self, **info) -> None: ...      # stage, done, total, current, url
    def should_stop(self) -> bool: return False
    def shot(self, page, force: bool = False) -> None: ...  # live frame of the browser page


HOOKS = Hooks()


def set_hooks(h: "Hooks | None") -> None:
    global HOOKS
    HOOKS = h or Hooks()


def log(msg: str) -> None:
    """Print without crashing on old Windows consoles."""
    try:
        HOOKS.log(msg)
    except Exception:
        pass
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "replace").decode(), flush=True)


# ==========================================================================
# Stage 1: scrape Google Maps
# ==========================================================================

CARD_JS = r"""
(feed) => {
  const out = [];
  const links = feed.querySelectorAll('a[href*="/maps/place/"]');
  for (const a of links) {
    const card = a.closest('[role="article"]') || a.parentElement;
    const rating = card.querySelector('[role="img"][aria-label*="star"]');
    let website = '';
    for (const w of card.querySelectorAll('a[href]')) {
      const lab = (w.getAttribute('aria-label') || '').toLowerCase();
      const dv = (w.getAttribute('data-value') || '').toLowerCase();
      if ((lab.startsWith('visit') && lab.includes('website')) || dv === 'website') {
        website = w.href; break;
      }
    }
    out.push({
      name: a.getAttribute('aria-label') || '',
      maps_url: a.href,
      rating_label: rating ? rating.getAttribute('aria-label') : '',
      website: website,
      card_text: card.innerText || ''
    });
  }
  return out;
}
"""

DETAIL_JS = r"""
() => {
  const q = (s) => document.querySelector(s);
  const main = document.querySelector('div[role="main"][aria-label]') || document;
  const h1 = main.querySelector('h1');
  const lab = (sel) => {
    const el = main.querySelector(sel);
    return el ? (el.getAttribute('aria-label') || el.innerText || '') : '';
  };
  let website = '';
  const w = main.querySelector('a[data-item-id="authority"]') ||
            main.querySelector('a[aria-label^="Website:"]');
  if (w) website = w.href;
  let phone = lab('button[data-item-id^="phone:tel:"]') || lab('button[aria-label^="Phone:"]');
  let address = lab('button[data-item-id="address"]') || lab('button[aria-label^="Address:"]');
  let plus = lab('button[data-item-id="oloc"]') || lab('button[aria-label^="Plus code:"]');
  let category = '';
  const cat = main.querySelector('button[jsaction*="category"]');
  if (cat) category = cat.innerText;
  let rating = '', reviews = '';
  for (const im of main.querySelectorAll('[role="img"][aria-label]')) {
    const l = im.getAttribute('aria-label');
    if (!rating && /^[0-9.,]+\s+stars?$/i.test(l.trim())) rating = l;
    if (!reviews && /^[0-9.,]+\s+reviews?$/i.test(l.trim())) reviews = l;
  }
  let whatsapp = '';
  const wa = main.querySelector('a[href*="wa.me/"]');
  if (wa) whatsapp = wa.href;
  const text = main.innerText || '';
  return {
    name: h1 ? h1.innerText : '',
    category, address, phone, plus_code: plus, website, rating, reviews, whatsapp,
    closed: /Permanently closed/i.test(text) ? 'permanently' :
            (/Temporarily closed/i.test(text) ? 'temporarily' : '')
  };
}
"""


def clean_label(value: str, prefix: str) -> str:
    value = (value or "").strip()
    if value.lower().startswith(prefix.lower()):
        value = value[len(prefix):]
    return value.strip(" :\n\t")


def parse_rating_label(label: str):
    """'4.9 stars 843 Reviews' -> (4.9, 843)."""
    rating, reviews = "", ""
    if not label:
        return rating, reviews
    m = re.search(r"([0-9]+(?:[.,][0-9])?)\s*star", label, re.I)
    if m:
        rating = m.group(1).replace(",", ".")
    m = re.search(r"([0-9][0-9,.\s]*)\s*review", label, re.I)
    if m:
        reviews = re.sub(r"[^0-9]", "", m.group(1))
    return rating, reviews


PHONE_IN_LINE = re.compile(r"·\s*(\+?\(?\d[\d\s\-().]{5,}\d)\s*$")
RATING_LINE = re.compile(r"^[0-9]+(?:[.,][0-9])?\s*(\([0-9,.]+\))?$|^\([0-9,.]+\)$|^No reviews$", re.I)
HOURS_START = re.compile(r"^(Open|Closed|Closes|Opens|Temporarily|Permanently)", re.I)
PRIVATE_USE = re.compile("[\ue000-\uf8ff]")


def parse_card_text(text: str) -> dict:
    """Pull category, short address, hours and phone out of a result card's text."""
    text = PRIVATE_USE.sub("", text or "")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    info = {"category": "", "short_address": "", "hours": "", "phone": ""}
    prev_rating = False
    for idx, line in enumerate(lines):
        if idx == 0:          # first line is the business name
            continue
        if RATING_LINE.match(line):
            prev_rating = True
            continue
        m = PHONE_IN_LINE.search(line)
        if m:
            if not info["phone"]:
                info["phone"] = m.group(1).strip()
            rest = line[: m.start()].strip(" ·")
            if rest and HOURS_START.match(rest) and not info["hours"]:
                info["hours"] = rest
            prev_rating = False
            continue
        if HOURS_START.match(line):
            if not info["hours"]:
                info["hours"] = line.strip(" ·")
            prev_rating = False
            continue
        if "·" in line:
            parts = [p.strip() for p in line.split("·") if p.strip()]
            if parts:
                if not info["category"] and not line.startswith("·"):
                    info["category"] = parts[0]
                    if len(parts) > 1:
                        info["short_address"] = parts[-1]
                elif not info["short_address"]:
                    info["short_address"] = parts[-1]
            prev_rating = False
            continue
        if prev_rating and not info["category"] and len(line) < 50:
            info["category"] = line
        prev_rating = False
    return info


def place_id_from_url(url: str) -> str:
    m = re.search(r"!19s(ChIJ[\w\-]+)", url or "")
    if m:
        return m.group(1)
    m = re.search(r"!1s(0x[0-9a-f]+:0x[0-9a-f]+)", url or "")
    return m.group(1) if m else ""


def handle_consent(page) -> None:
    """EU/UK consent wall: pick the most private choice ('Reject all')."""
    try:
        if "consent." in page.url:
            for label in ("Reject all", "Reject All", "Alle ablehnen", "Tout refuser", "Accept all"):
                btn = page.get_by_role("button", name=label)
                if btn.count():
                    btn.first.click()
                    page.wait_for_load_state("domcontentloaded")
                    time.sleep(2)
                    return
    except Exception:
        pass


def human_pause(lo: float, hi: float, page=None) -> None:
    """Random wait. With a page, keeps sending live frames to the admin panel while waiting."""
    end = time.time() + random.uniform(lo, hi)
    if page is None:
        time.sleep(max(0, end - time.time()))
        return
    while time.time() < end:
        HOOKS.shot(page)
        try:
            page.wait_for_timeout(min(400, max(50, int((end - time.time()) * 1000))))
        except Exception:
            time.sleep(0.3)


# Outlines what the scraper is reading, so the live view shows it (purely visual)
HIGHLIGHT_CARD_JS = r"""
(name) => {
  document.querySelectorAll('[data-mlf]').forEach(e => { e.style.outline=''; e.removeAttribute('data-mlf'); });
  for (const a of document.querySelectorAll('a[href*="/maps/place/"]')) {
    if ((a.getAttribute('aria-label') || '') === name) {
      const card = a.closest('[role="article"]') || a.parentElement;
      card.style.outline = '3px solid #e8590c'; card.setAttribute('data-mlf', '1');
      card.scrollIntoView({block: 'center'});
      break;
    }
  }
}
"""
HIGHLIGHT_DETAIL_JS = r"""
() => {
  const sel = ['h1', 'button[data-item-id="address"]', 'a[data-item-id="authority"]',
               'button[data-item-id^="phone:tel:"]', 'button[aria-label^="Address:"]',
               'a[aria-label^="Website:"]', 'button[aria-label^="Phone:"]'];
  for (const s of sel) for (const el of document.querySelectorAll('div[role="main"] ' + s)) {
    el.style.outline = '3px solid #e8590c'; el.style.outlineOffset = '2px';
  }
}
"""


def launch_browser(p, mode: str = "headless", lang: str = "en"):
    """mode: 'headless' (hidden) or 'chrome' (a real, visible Chrome window).
    'chrome' uses your installed Google Chrome if there is one, else Playwright's Chromium."""
    browser = None
    if mode == "chrome":
        try:
            browser = p.chromium.launch(channel="chrome", headless=False)
            log("[browser] opened your installed Google Chrome (visible)")
        except Exception:
            browser = p.chromium.launch(headless=False)
            log("[browser] Google Chrome not found, opened Playwright's Chromium window instead")
    else:
        browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(
        locale=f"{lang}-US" if lang == "en" else lang,
        user_agent=UA,
        viewport={"width": 1366, "height": 900},
    )
    return browser, ctx


def scrape_maps(query: str, max_results: int, headless: bool | None = None, details: bool = True,
                lang: str = "en", slow: float = 1.0, mode: str | None = None) -> list[dict]:
    if mode is None:
        mode = "chrome" if headless is False else "headless"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Playwright is not installed. Run:  pip install -r requirements.txt  "
                 "then  python -m playwright install chromium")

    url = f"https://www.google.com/maps/search/{quote_plus(query)}?hl={lang}"
    results: list[dict] = []
    with sync_playwright() as p:
        browser, ctx = launch_browser(p, mode, lang)
        page = ctx.new_page()
        log(f"[maps] opening: {url}")
        HOOKS.progress(stage="opening Google Maps", done=0, total=max_results, current=query, url=url)
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        handle_consent(page)
        HOOKS.shot(page, force=True)
        if "/sorry/" in page.url or "unusual traffic" in page.content().lower()[:20000]:
            log("[maps] Google is showing an 'unusual traffic' check. Stopping (not bypassing it). "
                "Wait a few hours, use fewer listings or --slow 2.")
            browser.close()
            return results

        # Wait for either a results feed or a single place page
        try:
            page.wait_for_selector('div[role="feed"], h1', timeout=25000)
        except Exception:
            log("[maps] no results feed appeared (blocked, captcha or no results).")
            browser.close()
            return results

        feed = page.query_selector('div[role="feed"]')
        if not feed:
            # Maps jumped straight to one place
            data = page.evaluate(DETAIL_JS)
            data["maps_url"] = page.url
            results.append(normalise_detail(data, {}))
            browser.close()
            return results

        # ---- scroll the feed until we have enough cards or reach the end
        seen = {}
        stale_rounds = 0
        while len(seen) < max_results and stale_rounds < 6:
            if HOOKS.should_stop():
                log("[maps] stop requested")
                break
            cards = feed.evaluate(CARD_JS)
            before = len(seen)
            for c in cards:
                key = place_id_from_url(c["maps_url"]) or c["maps_url"].split("?")[0]
                if key not in seen:
                    seen[key] = c
            log(f"[maps] cards so far: {len(seen)}")
            HOOKS.progress(stage="scrolling results", done=min(len(seen), max_results),
                           total=max_results, current=f"{len(seen)} listings found", url=page.url)
            if cards:
                try:
                    page.evaluate(HIGHLIGHT_CARD_JS, cards[-1].get("name", ""))
                except Exception:
                    pass
            HOOKS.shot(page)
            if len(seen) >= max_results:
                break
            body = page.inner_text("body")
            if "reached the end of the list" in body:
                log("[maps] reached the end of the list")
                break
            feed.evaluate("(f) => f.scrollTo(0, f.scrollHeight)")
            human_pause(1.5 * slow, 3.0 * slow, page)
            stale_rounds = stale_rounds + 1 if len(seen) == before else 0

        cards = list(seen.values())[:max_results]
        log(f"[maps] collected {len(cards)} listings")

        # ---- optionally open every listing for full address / category / closed status
        detail_page = ctx.new_page() if details else None
        for i, card in enumerate(cards, 1):
            if HOOKS.should_stop():
                log("[maps] stop requested, keeping what was collected")
                break
            HOOKS.progress(stage="reading listings", done=i - 1, total=len(cards),
                           current=card.get("name", ""), url=card.get("maps_url", ""))
            detail = {}
            if details:
                try:
                    detail_page.goto(card["maps_url"], wait_until="domcontentloaded", timeout=45000)
                    handle_consent(detail_page)
                    detail_page.wait_for_selector('div[role="main"] h1', timeout=15000)
                    human_pause(0.8 * slow, 1.6 * slow, detail_page)  # let the info rows render
                    detail = detail_page.evaluate(DETAIL_JS)
                    try:
                        detail_page.evaluate(HIGHLIGHT_DETAIL_JS)
                    except Exception:
                        pass
                    HOOKS.shot(detail_page, force=True)
                except Exception as e:  # keep the card data if detail fails
                    log(f"[maps]   detail failed for {card['name'][:40]}: {type(e).__name__}")
                human_pause(1.2 * slow, 2.8 * slow, detail_page)
            row = normalise_detail(detail, card)
            results.append(row)
            HOOKS.progress(stage="reading listings", done=i, total=len(cards),
                           current=row["name"], url=card.get("maps_url", ""), row=row)
            log(f"[maps] {i}/{len(cards)} {row['name'][:50]} | {row['phone'] or '-'} | "
                f"{row['website'] or 'NO WEBSITE'}")
        browser.close()
    return results


def normalise_detail(detail: dict, card: dict) -> dict:
    card_info = parse_card_text(card.get("card_text", ""))
    c_rating, c_reviews = parse_rating_label(card.get("rating_label", ""))
    d_rating, _ = parse_rating_label(detail.get("rating", ""))
    _, d_reviews = parse_rating_label(detail.get("reviews", ""))
    website = detail.get("website") or card.get("website") or ""
    website = unwrap_google_redirect(website)
    maps_url = card.get("maps_url") or detail.get("maps_url", "")
    return {
        "name": (detail.get("name") or card.get("name") or "").strip(),
        "category": (detail.get("category") or card_info["category"]).strip(),
        "address": clean_label(detail.get("address", ""), "Address") or card_info["short_address"],
        "phone": clean_label(detail.get("phone", ""), "Phone") or card_info["phone"],
        "website": website,
        "rating": d_rating or c_rating,
        "reviews": d_reviews or c_reviews,
        "hours_note": card_info["hours"],
        "plus_code": clean_label(detail.get("plus_code", ""), "Plus code"),
        "whatsapp": detail.get("whatsapp", ""),
        "closed": detail.get("closed", "") or (
            "permanently" if "permanently closed" in card.get("card_text", "").lower() else
            "temporarily" if "temporarily closed" in card.get("card_text", "").lower() else ""),
        "maps_url": maps_url.split("&g_ep=")[0],
        "place_id": place_id_from_url(maps_url),
    }


def unwrap_google_redirect(url: str) -> str:
    """Maps sometimes wraps sites as google.com/url?q=... ; return the real address."""
    if not url:
        return ""
    if "google." in url and "/url?" in url:
        m = re.search(r"[?&](?:q|url)=([^&]+)", url)
        if m:
            return unquote(m.group(1))
    return url


# ==========================================================================
# Stage 2: verify
# ==========================================================================

def normalise_phone(raw: str, country: str) -> dict:
    out = {"phone_e164": "", "phone_valid": "", "phone_type": ""}
    if not raw:
        return out
    if phonenumbers is None:
        digits = re.sub(r"[^\d+]", "", raw)
        out["phone_e164"] = digits
        out["phone_valid"] = "unknown"
        return out
    try:
        num = phonenumbers.parse(raw, country or None)
        valid = phonenumbers.is_valid_number(num)
        out["phone_e164"] = phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)
        out["phone_valid"] = "yes" if valid else "no"
        t = phonenumbers.number_type(num)
        names = {
            phonenumbers.PhoneNumberType.MOBILE: "mobile",
            phonenumbers.PhoneNumberType.FIXED_LINE: "landline",
            phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "landline_or_mobile",
            phonenumbers.PhoneNumberType.TOLL_FREE: "toll_free",
            phonenumbers.PhoneNumberType.VOIP: "voip",
        }
        out["phone_type"] = names.get(t, "other")
    except Exception:
        out["phone_valid"] = "no"
    return out


def site_kind(url: str) -> str:
    if not url:
        return "none"
    host = (urlparse(url if "://" in url else "http://" + url).hostname or "").lower()
    if any(s in host for s in SOCIAL_OR_DIRECTORY):
        return "social_or_directory"
    if any(host.endswith(s) or s in host for s in BUILDER_SUBDOMAINS):
        return "free_builder"
    return "own_domain"


def decode_cfemail(hexstr: str) -> str:
    try:
        key = int(hexstr[:2], 16)
        return "".join(chr(int(hexstr[i:i + 2], 16) ^ key) for i in range(2, len(hexstr), 2))
    except Exception:
        return ""


def extract_emails(page_html: str) -> set[str]:
    found = set()
    if not page_html:
        return found
    text = html.unescape(page_html)
    for m in re.finditer(r'mailto:([^"\'?>\s]+)', text, re.I):
        found.add(unquote(m.group(1)))
    for m in re.finditer(r'data-cfemail="([0-9a-fA-F]+)"', text):
        e = decode_cfemail(m.group(1))
        if e:
            found.add(e)
    # simple obfuscations: name [at] domain [dot] com
    deob = re.sub(r"\s*[\[\(]\s*at\s*[\]\)]\s*", "@", text, flags=re.I)
    deob = re.sub(r"\s*[\[\(]\s*dot\s*[\]\)]\s*", ".", deob, flags=re.I)
    for m in EMAIL_RE.finditer(deob):
        found.add(m.group(0))
    clean = set()
    for e in found:
        e = e.strip().strip(".,;:").lower()
        if not EMAIL_RE.fullmatch(e):
            continue
        if any(j in e for j in JUNK_EMAIL_PARTS):
            continue
        clean.add(e)
    return clean


_MX_CACHE: dict[str, str] = {}


def mx_check(domain: str, session=None) -> str:
    """'yes' if the domain has MX records, 'no' if it clearly has none, '' if unknown."""
    domain = (domain or "").lower().strip()
    if not domain:
        return ""
    if domain in _MX_CACHE:
        return _MX_CACHE[domain]
    result = ""
    if dns_resolver is not None:
        try:
            answers = dns_resolver.resolve(domain, "MX", lifetime=6)
            result = "yes" if len(answers) else "no"
        except Exception as e:
            name = type(e).__name__
            if name in ("NXDOMAIN", "NoAnswer"):
                result = "no"
    if not result and session is not None:  # fallback: DNS over HTTPS (free, no key)
        try:
            r = session.get("https://cloudflare-dns.com/dns-query",
                            params={"name": domain, "type": "MX"},
                            headers={"accept": "application/dns-json"}, timeout=8)
            data = r.json()
            result = "yes" if data.get("Answer") else "no"
        except Exception:
            result = ""
    _MX_CACHE[domain] = result
    return result


def fetch(session, url: str, timeout: float = 12):
    t0 = time.time()
    r = session.get(url, timeout=timeout, allow_redirects=True,
                    headers={"User-Agent": UA, "Accept-Language": "en"})
    return r, int((time.time() - t0) * 1000)


def check_website(url: str, session) -> dict:
    out = {
        "site_kind": site_kind(url), "site_status": "", "site_final_url": "",
        "site_https": "", "site_load_ms": "", "site_mobile_ready": "",
        "site_title": "", "site_copyright_year": "", "site_platform": "",
        "site_issues": "", "emails": "", "email_best": "", "email_mx": "",
        "email_matches_site": "",
    }
    if not url or out["site_kind"] == "social_or_directory":
        return out
    if "://" not in url:
        url = "http://" + url
    issues = []
    r = None
    try:
        r, ms = fetch(session, url)
    except Exception as e:
        # https failing? try plain http once
        if url.startswith("https://"):
            try:
                r, ms = fetch(session, "http://" + url[8:])
                issues.append("ssl_or_https_broken")
            except Exception:
                r = None
        if r is None:
            out["site_status"] = "down"
            out["site_issues"] = f"not_loading({type(e).__name__})"
            return out
    out["site_status"] = str(r.status_code)
    out["site_final_url"] = r.url
    out["site_https"] = "yes" if r.url.startswith("https://") else "no"
    out["site_load_ms"] = str(ms)
    if r.status_code >= 400:
        issues.append(f"http_{r.status_code}")
    if out["site_https"] == "no":
        issues.append("no_https")
    if ms > 4000:
        issues.append("slow")
    body = r.text if "text" in (r.headers.get("content-type", "") or "text") else ""
    low = body.lower()
    if len(body) < 1500:
        issues.append("almost_empty_page")
    if any(p in low for p in ("domain is for sale", "buy this domain", "parked free",
                               "domain parking", "this domain may be for sale",
                               "account suspended", "website is under construction",
                               "coming soon")):
        issues.append("parked_or_placeholder")
    mobile = bool(re.search(r'<meta[^>]+name=["\']viewport["\']', body, re.I))
    out["site_mobile_ready"] = "yes" if mobile else "no"
    if not mobile:
        issues.append("not_mobile_friendly")
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    if m:
        out["site_title"] = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()[:120]
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})",
                                         body, re.I)]
    if years:
        y = max(years)
        out["site_copyright_year"] = str(y)
        if y <= THIS_YEAR - 3:
            issues.append(f"old_copyright_{y}")
    gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', body, re.I)
    platform = gen.group(1) if gen else ""
    for key, name in (("wp-content", "WordPress"), ("wix.com", "Wix"), ("squarespace", "Squarespace"),
                      ("shopify", "Shopify"), ("webflow", "Webflow"), ("godaddy", "GoDaddy builder"),
                      ("weebly", "Weebly"), ("jimdo", "Jimdo")):
        if not platform and key in low:
            platform = name
    out["site_platform"] = platform[:40]
    if "jquery-1." in low or "jquery/1." in low:
        issues.append("old_tech")

    # ---- find a public email: homepage + a few contact/about pages on the same site
    emails = extract_emails(body)
    base_host = (urlparse(r.url).hostname or "").lower()
    links = []
    if BeautifulSoup is not None and body:
        try:
            soup = BeautifulSoup(body, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                label = (a.get_text(" ", strip=True) + " " + href).lower()
                if any(h in label for h in CONTACT_HINTS):
                    full = urljoin(r.url, href)
                    if (urlparse(full).hostname or "").lower().endswith(base_host.replace("www.", "")):
                        links.append(full.split("#")[0])
        except Exception:
            pass
    for link in list(dict.fromkeys(links))[:3]:
        try:
            r2, _ = fetch(session, link, timeout=10)
            emails |= extract_emails(r2.text)
        except Exception:
            continue
    if emails:
        site_dom = base_host.replace("www.", "")
        ranked = sorted(emails, key=lambda e: (not e.endswith("@" + site_dom),
                                               not e.split("@")[0] in ("info", "contact", "hello", "enquiry", "appointments"),
                                               len(e)))
        best = ranked[0]
        out["emails"] = "; ".join(ranked[:5])
        out["email_best"] = best
        out["email_matches_site"] = "yes" if best.endswith("@" + site_dom) else "no"
        out["email_mx"] = mx_check(best.split("@")[1], session)
    out["site_issues"] = ", ".join(issues)
    return out


def score_lead(row: dict) -> tuple[int, str, str]:
    """Higher = needs a website more AND is reachable. Returns (score, label, reasons)."""
    s, why = 0, []
    kind = row.get("site_kind", "none")
    issues = row.get("site_issues", "")
    if kind == "none":
        s += 50; why.append("no website")
    elif kind == "social_or_directory":
        s += 45; why.append("only a social/directory page")
    else:
        if row.get("site_status") == "down" or "http_" in issues or "parked" in issues:
            s += 40; why.append("website broken/parked")
        if kind == "free_builder":
            s += 15; why.append("free builder site")
        if "no_https" in issues or "ssl" in issues:
            s += 12; why.append("no https")
        if "not_mobile_friendly" in issues:
            s += 15; why.append("not mobile friendly")
        if "old_copyright" in issues:
            s += 10; why.append("looks outdated")
        if "slow" in issues:
            s += 5; why.append("slow")
        if "almost_empty" in issues:
            s += 8; why.append("nearly empty page")
    if row.get("phone_valid") == "yes":
        s += 10; why.append("valid phone")
    if row.get("email_mx") == "yes":
        s += 10; why.append("email with live mail server")
    try:
        if int(row.get("reviews") or 0) >= 20:
            s += 5; why.append("active (20+ reviews)")
    except ValueError:
        pass
    s = min(s, 100)
    label = "HOT" if s >= 60 else "WARM" if s >= 35 else "COLD"
    return s, label, "; ".join(why)


def dedupe(rows: list[dict]) -> list[dict]:
    out, keys = [], set()
    for r in rows:
        k_place = r.get("place_id")
        k_phone = r.get("phone_e164") or re.sub(r"\D", "", r.get("phone", ""))
        k_name = re.sub(r"\W", "", (r.get("name", "") + r.get("address", "")[:25]).lower())
        ks = [k for k in (("p", k_place), ("t", k_phone), ("n", k_name)) if k[1]]
        # same phone but different place = a chain/branch; keep it, only drop exact dupes
        if any(k in keys for k in ks if k[0] in ("p", "n")):
            continue
        keys.update(ks)
        out.append(r)
    return out


def verify(rows: list[dict], country: str, offline: bool = False, workers: int = 6) -> list[dict]:
    for r in rows:
        r.update(normalise_phone(r.get("phone", ""), country))
    rows = dedupe(rows)
    if not offline and requests is None:
        log("[verify] 'requests' not installed: skipping website checks")
        offline = True

    def work(r):
        if HOOKS.should_stop():
            r["site_issues"] = r.get("site_issues") or "not checked (stopped)"
            r.setdefault("site_kind", site_kind(r.get("website", "")))
            return r
        if offline:
            r.update({"site_kind": site_kind(r.get("website", ""))})
            if r.get("website", "").startswith("http://"):
                r["site_issues"] = "no_https (from link, not loaded)"
            return r
        s = requests.Session()
        s.headers["User-Agent"] = UA
        try:
            r.update(check_website(r.get("website", ""), s))
        except Exception as e:
            r["site_issues"] = f"check_failed({type(e).__name__})"
            r.setdefault("site_kind", site_kind(r.get("website", "")))
        if not r.get("email_best") and r.get("osm_email"):   # email listed on the map itself
            e = r["osm_email"].split(";")[0].strip().lower()
            if EMAIL_RE.fullmatch(e):
                r["email_best"] = r["emails"] = e
                r["email_mx"] = mx_check(e.split("@")[1], s)
        return r

    if offline:
        rows = [work(r) for r in rows]
    else:
        log(f"[verify] checking {len(rows)} websites / emails ...")
        total = len(rows)
        HOOKS.progress(stage="checking websites & emails", done=0, total=total, current="", url="")
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(work, r): r for r in rows}
            for n, fut in enumerate(cf.as_completed(futs), 1):
                r = futs[fut]
                log(f"[verify] {n}/{total} {r.get('name', '')[:45]} | "
                    f"{r.get('site_status') or r.get('site_kind', '')} | {r.get('email_best') or '-'}")
                HOOKS.progress(stage="checking websites & emails", done=n, total=total,
                               current=r.get("name", ""), url=r.get("website", ""))

    for r in rows:
        reasons = []
        if r.get("closed"):
            reasons.append(f"CLOSED ({r['closed']})")
        if r.get("phone_valid") == "yes":
            reasons.append("phone valid")
        if r.get("email_mx") == "yes":
            reasons.append("email domain has MX")
        if r.get("site_status", "").startswith("2"):
            reasons.append("website loads")
        r["verified"] = "yes" if (not r.get("closed") and r.get("name")
                                  and (r.get("phone_valid") == "yes" or r.get("email_mx") == "yes")) else "no"
        r["verified_reasons"] = ", ".join(reasons)
        r["score"], r["lead_label"], r["score_reasons"] = score_lead(r)
        if offline:
            r["checks_note"] = "offline run: website/email/MX not checked"
    rows.sort(key=lambda r: (r["verified"] != "yes", -r["score"]))
    return rows


# ==========================================================================
# Output
# ==========================================================================

COLUMNS = [
    "lead_label", "score", "verified", "name", "category", "phone", "phone_e164", "phone_valid",
    "phone_type", "whatsapp", "website", "site_kind", "site_status", "site_https",
    "site_mobile_ready", "site_copyright_year", "site_load_ms", "site_platform", "site_issues",
    "email_best", "email_mx", "email_matches_site", "emails", "address", "rating", "reviews",
    "hours_note", "closed", "score_reasons", "verified_reasons", "site_title", "site_final_url",
    "plus_code", "maps_url", "place_id", "source", "years_in_business", "checks_note",
]


def write_csv(rows: list[dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLUMNS})


def write_xlsx(rows: list[dict], path: Path) -> bool:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        log("[out] openpyxl not installed, skipping .xlsx (pip install openpyxl)")
        return False
    wb = Workbook()
    ws = wb.active
    ws.title = "leads"
    ws.append(COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True)
    fills = {"HOT": "FFC7CE", "WARM": "FFEB9C", "COLD": "E7E6E6"}
    for r in rows:
        ws.append([r.get(k, "") for k in COLUMNS])
        fill = fills.get(r.get("lead_label"))
        if fill:
            ws.cell(row=ws.max_row, column=1).fill = PatternFill("solid", fgColor=fill)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for col, width in (("D", 34), ("K", 32), ("S", 40), ("T", 30), ("X", 45)):
        ws.column_dimensions[col].width = width
    wb.save(path)
    return True


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:50] or "leads"


# ==========================================================================
# CLI
# ==========================================================================

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Free Google Maps lead finder + verifier")
    p.add_argument("query", help='what to search, e.g. "dentist"  (or the word verify, see below)')
    p.add_argument("extra", nargs="?", help="with 'verify': path to a *_raw.json file")
    p.add_argument("--location", "-l", default="", help='e.g. "Pune" or "London"')
    p.add_argument("--max", "-m", type=int, default=30, help="max listings (default 30)")
    p.add_argument("--country", "-c", default="IN",
                   help="2-letter country for phone checks: IN, GB, US ... (default IN)")
    p.add_argument("--out", "-o", default="", help="output CSV path")
    p.add_argument("--xlsx", action="store_true", help="also write an Excel file")
    p.add_argument("--fast", action="store_true",
                   help="don't open each listing (faster, fewer requests, short address only)")
    p.add_argument("--source", "-s", default="google_maps",
                   help="google_maps (default), osm (OpenStreetMap, free API) or yellowpages (USA)")
    p.add_argument("--mode", default="headless", choices=["headless", "chrome"],
                   help="headless = hidden browser (default); chrome = open a real, visible Chrome window")
    p.add_argument("--headful", action="store_true", help="same as --mode chrome")
    p.add_argument("--slow", type=float, default=1.0, help="delay multiplier, e.g. 2 = twice as slow")
    p.add_argument("--no-verify", action="store_true", help="only scrape, skip website/email checks")
    p.add_argument("--offline", action="store_true", help="verify without network (phones only)")
    p.add_argument("--only-prospects", action="store_true",
                   help="keep only verified leads scored WARM or HOT")
    return p


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    out_dir = Path(".")

    if args.query == "verify":
        if not args.extra:
            sys.exit("usage: python maps_leads.py verify leads_raw.json [--country IN]")
        raw_path = Path(args.extra)
        rows = json.loads(raw_path.read_text(encoding="utf-8"))
        base = args.out or str(raw_path).replace("_raw.json", "") + ".csv"
    else:
        if args.max > 120:
            log("[!] --max capped at 120 to stay low-volume")
            args.max = 120
        import sources
        query = f"{args.query} in {args.location}" if args.location else args.query
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
        src = args.source.lower()
        base = args.out or str(out_dir / f"leads_{src}_{slug(query)}_{stamp}.csv")
        mode = "chrome" if args.headful else args.mode
        rows = sources.run_source(src, args.query, args.location, args.max, mode=mode,
                                  details=not args.fast, slow=args.slow)
        raw_path = Path(base.replace(".csv", "") + "_raw.json")
        raw_path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"[out] raw listings saved: {raw_path}")
        if not rows:
            sys.exit("No listings found. Try --headful to see what Google showed.")

    if not args.no_verify:
        rows = verify(rows, args.country.upper(), offline=args.offline)
    if args.only_prospects:
        rows = [r for r in rows if r.get("verified") == "yes" and r.get("lead_label") in ("HOT", "WARM")]

    csv_path = Path(base if base.endswith(".csv") else base + ".csv")
    write_csv(rows, csv_path)
    log(f"[out] CSV: {csv_path}  ({len(rows)} leads)")
    if args.xlsx and write_xlsx(rows, csv_path.with_suffix(".xlsx")):
        log(f"[out] Excel: {csv_path.with_suffix('.xlsx')}")
    hot = sum(1 for r in rows if r.get("lead_label") == "HOT")
    nosite = sum(1 for r in rows if r.get("site_kind") in ("none", "social_or_directory"))
    ver = sum(1 for r in rows if r.get("verified") == "yes")
    log(f"[done] verified: {ver} | HOT: {hot} | no real website: {nosite}")


if __name__ == "__main__":
    main()
