"""
Lead sources for Google Maps Lead Scraper. Every source returns rows in the same format
as Google Maps, so the same verify + score + export works for all of them.

  google_maps  - Google Maps (Playwright).           Worldwide.  Google's terms forbid scraping.
  osm          - OpenStreetMap via the free Overpass API (no browser, no scraping,
                 open data under ODbL - credit "© OpenStreetMap contributors").
                 Worldwide. Fewer phones/websites than Google, no ratings.
  yellowpages  - YellowPages.com (Playwright).       USA only.   Their terms forbid scraping.

Checked and dropped on 1 Dec 2026 (they block automated browsers or need login):
  yell.com (Cloudflare bot check), justdial.com (Access Denied), indiamart (contacts behind login).
"""

from __future__ import annotations

import re
import time
from urllib.parse import quote_plus, urljoin

import maps_leads as ml

SOURCES = {
    "google_maps": "Google Maps (worldwide)",
    "osm": "OpenStreetMap (worldwide, free open data)",
    "yellowpages": "YellowPages.com (USA)",
}

BOT_PAGE = re.compile(r"just a moment|access denied|unusual traffic|are you a robot|captcha|"
                      r"verify you are human|security verification", re.I)


def run_source(source: str, query: str, location: str, max_results: int, mode: str = "headless",
               details: bool = True, slow: float = 1.0) -> list[dict]:
    source = (source or "google_maps").lower()
    if source == "google_maps":
        full = f"{query} in {location}" if location else query
        rows = ml.scrape_maps(full, max_results, mode=mode, details=details, slow=slow)
    elif source == "osm":
        rows = scrape_osm(query, location, max_results)
    elif source == "yellowpages":
        rows = scrape_yellowpages(query, location, max_results, mode=mode, slow=slow)
    else:
        raise ValueError(f"unknown source '{source}'. Choose: {', '.join(SOURCES)}")
    for r in rows:
        r["source"] = source
    return rows


# ==========================================================================
# OpenStreetMap (Nominatim to find the area + Overpass to list businesses)
# ==========================================================================

OSM_UA = "MapsLeadFinder/1.0 (local lead research tool)"
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]

# niche word -> OSM tag filters
OSM_TAGS = {
    "dentist": ['"amenity"="dentist"', '"healthcare"="dentist"'],
    "dental": ['"amenity"="dentist"', '"healthcare"="dentist"'],
    "doctor": ['"amenity"="doctors"', '"healthcare"="doctor"'],
    "clinic": ['"amenity"="clinic"', '"healthcare"="clinic"'],
    "hospital": ['"amenity"="hospital"'],
    "pharmacy": ['"amenity"="pharmacy"'],
    "chemist": ['"amenity"="pharmacy"'],
    "physio": ['"healthcare"="physiotherapist"'],
    "vet": ['"amenity"="veterinary"'],
    "restaurant": ['"amenity"="restaurant"'],
    "cafe": ['"amenity"="cafe"'],
    "coffee": ['"amenity"="cafe"'],
    "bar": ['"amenity"="bar"', '"amenity"="pub"'],
    "pub": ['"amenity"="pub"'],
    "bakery": ['"shop"="bakery"'],
    "gym": ['"leisure"="fitness_centre"'],
    "fitness": ['"leisure"="fitness_centre"'],
    "yoga": ['"sport"="yoga"', '"leisure"="fitness_centre"]["sport"="yoga"'],
    "salon": ['"shop"="hairdresser"', '"shop"="beauty"'],
    "hair": ['"shop"="hairdresser"'],
    "barber": ['"shop"="hairdresser"'],
    "beauty": ['"shop"="beauty"'],
    "spa": ['"leisure"="spa"', '"shop"="massage"'],
    "hotel": ['"tourism"="hotel"', '"tourism"="guest_house"'],
    "lawyer": ['"office"="lawyer"'],
    "solicitor": ['"office"="lawyer"'],
    "accountant": ['"office"="accountant"'],
    "estate agent": ['"office"="estate_agent"'],
    "real estate": ['"office"="estate_agent"'],
    "insurance": ['"office"="insurance"'],
    "plumber": ['"craft"="plumber"'],
    "electrician": ['"craft"="electrician"'],
    "carpenter": ['"craft"="carpenter"'],
    "roofer": ['"craft"="roofer"'],
    "photographer": ['"craft"="photographer"', '"shop"="photo"'],
    "mechanic": ['"shop"="car_repair"'],
    "car repair": ['"shop"="car_repair"'],
    "garage": ['"shop"="car_repair"'],
    "car dealer": ['"shop"="car"'],
    "florist": ['"shop"="florist"'],
    "optician": ['"shop"="optician"'],
    "school": ['"amenity"="school"'],
    "tuition": ['"amenity"="prep_school"', '"office"="educational_institution"'],
    "driving school": ['"amenity"="driving_school"'],
    "jeweller": ['"shop"="jewelry"'],
    "furniture": ['"shop"="furniture"'],
    "clothes": ['"shop"="clothes"'],
    "boutique": ['"shop"="boutique"', '"shop"="clothes"'],
}


def osm_filters(query: str) -> list[str]:
    q = query.lower().strip()
    for key in sorted(OSM_TAGS, key=len, reverse=True):
        if key in q:
            return OSM_TAGS[key]
    # unknown niche: match business names that contain the words
    word = re.sub(r'["\\]', "", q)
    return [f'"name"~"{w}",i' for w in [word]]


def _osm_area(location: str, session) -> str:
    r = session.get("https://nominatim.openstreetmap.org/search",
                    params={"q": location, "format": "jsonv2", "limit": 1},
                    headers={"User-Agent": OSM_UA, "Accept-Language": "en"}, timeout=20)
    r.raise_for_status()
    data = r.json()
    if not data:
        raise RuntimeError(f"OpenStreetMap could not find the place '{location}'")
    hit = data[0]
    ml.log(f"[osm] area: {hit.get('display_name', location)[:90]}")
    if hit.get("osm_type") == "relation":
        return f"area({3600000000 + int(hit['osm_id'])})->.a;", "(area.a)"
    s, n, w, e = hit["boundingbox"]
    return "", f"({s},{w},{n},{e})"


def scrape_osm(query: str, location: str, max_results: int) -> list[dict]:
    import requests
    if not location:
        raise RuntimeError("OpenStreetMap needs a location (city or area)")
    s = requests.Session()
    ml.HOOKS.progress(stage="finding the area on OpenStreetMap", done=0, total=max_results,
                      current=location, url="https://nominatim.openstreetmap.org")
    area_def, scope = _osm_area(location, s)
    parts = "".join(f"nwr[{f}]{scope};" for f in osm_filters(query))
    ql = f"[out:json][timeout:60];{area_def}({parts});out center tags {int(max_results) * 2};"
    data = None
    for ep in OVERPASS:
        ml.HOOKS.progress(stage="asking the Overpass API", done=0, total=max_results, current=query, url=ep)
        ml.log(f"[osm] query {ep}")
        try:
            r = s.post(ep, data={"data": ql}, headers={"User-Agent": OSM_UA}, timeout=90)
            if r.status_code == 200:
                data = r.json()
                break
            ml.log(f"[osm]   {ep} answered {r.status_code}, trying the next server")
        except Exception as e:
            ml.log(f"[osm]   {ep} failed ({type(e).__name__}), trying the next server")
        time.sleep(2)
    if data is None:
        raise RuntimeError("all Overpass servers failed, try again in a few minutes")
    rows = []
    for el in data.get("elements", []):
        t = el.get("tags", {})
        if not t.get("name"):
            continue
        g = lambda *keys: next((t[k] for k in keys if t.get(k)), "")
        addr = ", ".join(x for x in [
            " ".join(x for x in [g("addr:housenumber"), g("addr:street")] if x),
            g("addr:suburb"), g("addr:city", "addr:town", "addr:village"), g("addr:postcode")] if x)
        cat = next((f"{k}={t[k]}" for k in ("amenity", "healthcare", "shop", "office", "craft", "leisure", "tourism") if t.get(k)), "")
        website = g("website", "contact:website", "url")
        if website and "://" not in website:
            website = "http://" + website
        if not website and g("contact:facebook", "facebook"):
            fb = g("contact:facebook", "facebook")
            website = fb if fb.startswith("http") else f"https://www.facebook.com/{fb}"
        row = {
            "name": t["name"], "category": cat.split("=")[-1].replace("_", " "), "address": addr,
            "phone": g("phone", "contact:phone", "contact:mobile").split(";")[0].strip(),
            "website": website, "rating": "", "reviews": "", "hours_note": g("opening_hours"),
            "plus_code": "", "whatsapp": g("contact:whatsapp"), "closed": "",
            "maps_url": f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
            "place_id": f"osm:{el['type']}/{el['id']}",
            "osm_email": g("email", "contact:email"),
        }
        rows.append(row)
        ml.HOOKS.progress(stage="reading OpenStreetMap results", done=len(rows), total=max_results,
                          current=row["name"], url=row["maps_url"], row=row)
        ml.log(f"[osm] {len(rows)} {row['name'][:50]} | {row['phone'] or '-'} | {row['website'] or 'NO WEBSITE'}")
        if len(rows) >= max_results:
            break
    ml.log(f"[osm] {len(rows)} businesses found (data © OpenStreetMap contributors)")
    return rows


# ==========================================================================
# YellowPages.com (USA)
# ==========================================================================

YP_JS = r"""
() => {
  const out = [];
  let cards = document.querySelectorAll('.search-results.organic .result');
  if (!cards.length) cards = document.querySelectorAll('.result');
  const words = {one:1, two:2, three:3, four:4, five:5};
  for (const c of cards) {
    const a = c.querySelector('a.business-name') || c.querySelector('h2 a[href*="/mip/"]');
    if (!a) continue;
    const txt = (sel) => { const e = c.querySelector(sel); return e ? e.innerText.trim() : ''; };
    let phone = txt('.phones');
    if (!phone) { const m = (c.innerText || '').match(/\(\d{3}\)\s*\d{3}-\d{4}/); phone = m ? m[0] : ''; }
    let web = '';
    const w = c.querySelector('a.track-visit-website');
    if (w) web = w.href; else for (const l of c.querySelectorAll('a')) { if (l.innerText.trim() === 'Website') { web = l.href; break; } }
    let rating = '';
    const r = c.querySelector('.result-rating');
    if (r) { const cls = r.className.split(/\s+/); let v = 0; for (const k of cls) { if (words[k]) v = words[k]; if (k === 'half') v += 0.5; } rating = v ? String(v) : ''; }
    const cnt = (txt('.ratings .count') || '').replace(/[^0-9]/g, '');
    out.push({
      name: (a.innerText || '').replace(/^\d+\.\s*/, '').trim(),
      maps_url: a.href, phone,
      address: [txt('.street-address'), txt('.locality')].filter(Boolean).join(', ') || txt('.adr'),
      website: web, category: [...c.querySelectorAll('.categories a')].map(x => x.innerText.replace(/,$/, '')).join(', '),
      rating, reviews: cnt, years: txt('.years-in-business .count') || txt('.years-in-business'),
      closed: /permanently closed/i.test(c.innerText) ? 'permanently' : ''
    });
  }
  return out;
}
"""

YP_HIGHLIGHT_JS = r"""
() => { for (const c of document.querySelectorAll('.search-results.organic .result, .result')) {
          for (const s of ['a.business-name', '.phones', '.street-address', '.locality', 'a.track-visit-website']) {
            const e = c.querySelector(s); if (e) { e.style.outline = '2px solid #e8590c'; e.style.outlineOffset = '2px'; }
          } } }
"""


def scrape_yellowpages(query: str, location: str, max_results: int, mode: str = "headless",
                       slow: float = 1.0) -> list[dict]:
    if not location:
        raise RuntimeError("YellowPages needs a US location, e.g. 'Austin, TX'")
    from playwright.sync_api import sync_playwright
    rows, seen = [], set()
    with sync_playwright() as p:
        browser, ctx = ml.launch_browser(p, mode)
        page = ctx.new_page()
        for page_no in range(1, 8):
            if ml.HOOKS.should_stop() or len(rows) >= max_results:
                break
            url = (f"https://www.yellowpages.com/search?search_terms={quote_plus(query)}"
                   f"&geo_location_terms={quote_plus(location)}" + (f"&page={page_no}" if page_no > 1 else ""))
            ml.log(f"[yp] opening page {page_no}: {url}")
            ml.HOOKS.progress(stage=f"YellowPages results page {page_no}", done=len(rows),
                              total=max_results, current=f"{query} in {location}", url=url)
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            ml.human_pause(1.0 * slow, 2.0 * slow, page)
            if BOT_PAGE.search(page.title() or ""):
                ml.log("[yp] the site showed a bot check / access denied page, stopping (not bypassing it)")
                ml.HOOKS.shot(page, force=True)
                break
            try:
                page.evaluate(YP_HIGHLIGHT_JS)
            except Exception:
                pass
            ml.HOOKS.shot(page, force=True)
            found = page.evaluate(YP_JS)
            if not found:
                ml.log("[yp] no more results")
                break
            for c in found:
                key = c["maps_url"].split("?")[0]
                if key in seen:
                    continue
                seen.add(key)
                row = {"name": c["name"], "category": c["category"], "address": c["address"],
                       "phone": c["phone"], "website": c["website"], "rating": c["rating"],
                       "reviews": c["reviews"], "hours_note": "", "plus_code": "", "whatsapp": "",
                       "closed": c["closed"], "maps_url": urljoin("https://www.yellowpages.com", c["maps_url"]),
                       "place_id": "yp:" + key.rsplit("/", 1)[-1], "years_in_business": c.get("years", "")}
                rows.append(row)
                ml.HOOKS.progress(stage=f"YellowPages results page {page_no}", done=len(rows),
                                  total=max_results, current=row["name"], url=url, row=row)
                ml.log(f"[yp] {len(rows)}/{max_results} {row['name'][:50]} | {row['phone'] or '-'} | "
                       f"{row['website'] or 'NO WEBSITE'}")
                if len(rows) >= max_results:
                    break
            ml.human_pause(2.0 * slow, 4.0 * slow, page)
        browser.close()
    return rows
