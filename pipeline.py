"""Middle East Soft Power Observatory: monthly ingestion pipeline.

Pulls monthly indicators for each country and pillar, and writes
indicators.json in the same {rows, meta} shape the dashboard reads
(month, iso3, country, pillar, value).

Run monthly (cron, GitHub Actions, or a scheduled task), for example:
    python pipeline.py                      # 2024-01 to last full month
    python pipeline.py --start 2024-01 --end 2026-10

Free sources wired in:   GDELT (media volume + tone), Wikimedia (digital attention),
                         OpenAlex (science), IATI Datastore (aid; needs a free API key).
Manual / CSV inputs:     tourism arrivals and sport events (data/tourism.csv, data/sport_events.csv),
                         because national statistics releases have no common API.
"""
import argparse, csv, json, os, pathlib, time, urllib.parse, urllib.request
from datetime import date

COUNTRIES = {
    # iso3: (name, ISO2, GDELT query term, Wikipedia article titles by language)
    "ARE": ("UAE", "AE", '"United Arab Emirates" OR UAE', {"en": "United_Arab_Emirates", "ar": "الإمارات_العربية_المتحدة", "fr": "Émirats_arabes_unis"}),
    "SAU": ("Saudi Arabia", "SA", '"Saudi Arabia"', {"en": "Saudi_Arabia", "ar": "السعودية", "fr": "Arabie_saoudite"}),
    "QAT": ("Qatar", "QA", "Qatar", {"en": "Qatar", "ar": "قطر", "fr": "Qatar"}),
    "TUR": ("Türkiye", "TR", "Turkey OR Türkiye", {"en": "Turkey", "ar": "تركيا", "fr": "Turquie"}),
    "EGY": ("Egypt", "EG", "Egypt", {"en": "Egypt", "ar": "مصر", "fr": "Égypte"}),
    "ISR": ("Israel", "IL", "Israel", {"en": "Israel", "ar": "إسرائيل", "fr": "Israël"}),
    "IRN": ("Iran", "IR", "Iran", {"en": "Iran", "ar": "إيران", "fr": "Iran"}),
    "MAR": ("Morocco", "MA", "Morocco", {"en": "Morocco", "ar": "المغرب", "fr": "Maroc"}),
}
UA = {"User-Agent": "me-soft-power-observatory/0.1 (contact: you@example.org)"}


def get(url, as_json=True, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode("utf-8")
            return json.loads(body) if as_json else body
        except Exception as e:  # rate limits and timeouts are common on GDELT
            if i == retries - 1:
                raise
            time.sleep(5 * (i + 1))


def months(start, end):
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield f"{y}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def month_bounds(mo):
    y, m = map(int, mo.split("-"))
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    return date(y, m, 1), date(ny, nm, 1)


# ---------- GDELT: media volume (share of all articles) and average tone ----------
def gdelt(iso3, start, end):
    _, _, term, _ = COUNTRIES[iso3]
    out = {}
    s, _ = month_bounds(start)
    _, e = month_bounds(end)
    base = "https://api.gdeltproject.org/api/v2/doc/doc?"
    for mode, pillar in (("timelinevol", "media_volume"), ("timelinetone", "media_tone")):
        q = urllib.parse.urlencode({
            "query": term, "mode": mode, "format": "json",
            "startdatetime": s.strftime("%Y%m%d000000"), "enddatetime": e.strftime("%Y%m%d000000")})
        data = get(base + q)
        series = data.get("timeline", [{}])[0].get("data", [])
        by_month = {}
        for pt in series:  # daily points: {"date": "20250101T000000Z", "value": ...}
            mo = f"{pt['date'][:4]}-{pt['date'][4:6]}"
            by_month.setdefault(mo, []).append(float(pt["value"]))
        for mo, vals in by_month.items():
            out[(mo, pillar)] = sum(vals) / len(vals)
        time.sleep(6)  # GDELT asks for about one request every 5 seconds
    return out


# ---------- Wikimedia: monthly pageviews summed across language editions ----------
def wikipedia(iso3, start, end):
    _, _, _, titles = COUNTRIES[iso3]
    s, _ = month_bounds(start)
    e, _ = month_bounds(end)
    total = {}
    for lang, title in titles.items():
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
               f"{lang}.wikipedia/all-access/user/{urllib.parse.quote(title)}/monthly/"
               f"{s.strftime('%Y%m%d')}00/{e.strftime('%Y%m%d')}00")
        for it in get(url).get("items", []):
            mo = f"{it['timestamp'][:4]}-{it['timestamp'][4:6]}"
            total[mo] = total.get(mo, 0) + it["views"]
    return {(mo, "digital_attention"): v for mo, v in total.items()}


# ---------- OpenAlex: internationally co-authored publications per month ----------
def openalex(iso3, mo):
    _, iso2, _, _ = COUNTRIES[iso3]
    s, e = month_bounds(mo)
    flt = (f"institutions.country_code:{iso2},countries_distinct_count:>1,"
           f"from_publication_date:{s},to_publication_date:{date.fromordinal(e.toordinal() - 1)}")
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": flt, "per-page": 1, "mailto": "you@example.org"})
    return get(url)["meta"]["count"]


# ---------- IATI Datastore: disbursements reported by the country's agencies ----------
def iati(iso3, mo):
    key = os.environ.get("IATI_API_KEY")
    if not key:
        return None
    _, iso2, _, _ = COUNTRIES[iso3]
    s, e = month_bounds(mo)
    # NOTE: reporting-org identifiers vary by publisher (e.g. "XM-DAC-..." codes). Replace the
    # prefix match below with the exact org refs for each donor agency you track.
    q = (f'reporting_org_ref:{iso2}* AND transaction_type:3 AND '
         f'transaction_value_value_date:[{s}T00:00:00Z TO {e}T00:00:00Z}}')
    url = "https://api.iatistandard.org/datastore/transaction/select?" + urllib.parse.urlencode(
        {"q": q, "rows": 0, "stats": "true", "stats.field": "transaction_value_usd"})
    req = urllib.request.Request(url, headers={**UA, "Ocp-Apim-Subscription-Key": key})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    stats = data.get("stats", {}).get("stats_fields", {}).get("transaction_value_usd") or {}
    return stats.get("sum", 0.0)


# ---------- Manual CSVs: tourism and sport ----------
def read_csv(path, pillar):
    """CSV columns: month,iso3,value"""
    out = {}
    p = pathlib.Path(path)
    if p.exists() and p.stat().st_size > 0:
        for r in csv.DictReader(p.open(encoding="utf-8")):
            out[(r["month"], r["iso3"], pillar)] = float(r["value"])
    return out


def main():
    ap = argparse.ArgumentParser()
    today = date.today()
    last = date(today.year, today.month, 1).toordinal() - 1
    prev = date.fromordinal(last)
    ap.add_argument("--start", default="2024-01")
    ap.add_argument("--end", default=f"{prev.year}-{prev.month:02d}", help="defaults to last full month")
    ap.add_argument("--out", default="data/indicators.json")
    a = ap.parse_args()

    manual = {**read_csv("data/tourism.csv", "tourism"), **read_csv("data/sport_events.csv", "sport_events")}
    rows = []
    for iso3, (name, *_rest) in COUNTRIES.items():
        vals = {}
        vals.update(gdelt(iso3, a.start, a.end))
        vals.update(wikipedia(iso3, a.start, a.end))
        for mo in months(a.start, a.end):
            vals[(mo, "science")] = openalex(iso3, mo)
            aid = iati(iso3, mo)
            if aid is not None:
                vals[(mo, "aid")] = aid
        for (mo, ciso, pillar), v in manual.items():
            if ciso == iso3:
                vals[(mo, pillar)] = v
        for (mo, pillar), v in vals.items():
            if a.start <= mo <= a.end:
                rows.append({"month": mo, "iso3": iso3, "country": name, "pillar": pillar, "value": round(float(v), 4)})
        print(f"{name}: {len(vals)} values")

    code = pathlib.Path(__file__).read_text(encoding="utf-8")
    meta = [{"label": "observatory_pipeline.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Window", "value": f"{a.start} to {a.end}"}]
    pathlib.Path(a.out).write_text(json.dumps({"sample": False, "generated": date.today().isoformat(), "rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {a.out}")


if __name__ == "__main__":
    main()
