"""Middle East Soft Power Observatory: monthly ingestion pipeline.

Pulls monthly indicators for each country and pillar, and writes
indicators.json in the same {rows, meta} shape the dashboard reads
(month, iso3, country, pillar, value).

Run monthly (cron, GitHub Actions, or a scheduled task), for example:
    python pipeline.py                      # 2024-01 to last full month
    python pipeline.py --start 2024-01 --end 2026-10

Free sources wired in:   GDELT (media volume + tone), Wikimedia (digital attention),
                         OpenAlex (science), (aid now comes from data/aid.csv: OECD annual ODA figures).
Manual / CSV inputs:     tourism, sport events and aid (data/tourism.csv, data/sport_events.csv, data/aid.csv),
                         because national statistics releases have no common API.
"""
import argparse, csv, json, os, pathlib, time, urllib.parse, urllib.request
from datetime import date

COUNTRIES = {
    # iso3: (name, ISO2, GDELT query term, Wikipedia article titles by language)
    "ARE": ("UAE", "AE", '("United Arab Emirates" OR UAE)', {"en": "United_Arab_Emirates", "ar": "الإمارات_العربية_المتحدة", "fr": "Émirats_arabes_unis"}),
    "SAU": ("Saudi Arabia", "SA", '"Saudi Arabia"', {"en": "Saudi_Arabia", "ar": "السعودية", "fr": "Arabie_saoudite"}),
    "QAT": ("Qatar", "QA", "Qatar", {"en": "Qatar", "ar": "قطر", "fr": "Qatar"}),
    "TUR": ("Türkiye", "TR", "(Turkey OR Turkiye)", {"en": "Turkey", "ar": "تركيا", "fr": "Turquie"}),
    "EGY": ("Egypt", "EG", "Egypt", {"en": "Egypt", "ar": "مصر", "fr": "Égypte"}),
    "ISR": ("Israel", "IL", "Israel", {"en": "Israel", "ar": "إسرائيل", "fr": "Israël"}),
    "IRN": ("Iran", "IR", "Iran", {"en": "Iran", "ar": "إيران", "fr": "Iran"}),
    "MAR": ("Morocco", "MA", "Morocco", {"en": "Morocco", "ar": "المغرب", "fr": "Maroc"}),
    "OMN": ("Oman", "OM", "Oman", {"en": "Oman", "ar": "سلطنة_عمان", "fr": "Oman"}),
    "KWT": ("Kuwait", "KW", "Kuwait", {"en": "Kuwait", "ar": "الكويت", "fr": "Koweït"}),
    "BHR": ("Bahrain", "BH", "Bahrain", {"en": "Bahrain", "ar": "البحرين", "fr": "Bahreïn"}),
}

# Crisis-diplomacy coverage: news about the country together with mediation,
# ceasefire, negotiation, evacuation or humanitarian-corridor terms.
# Stored as its own pillar ("crisis_diplomacy"); not part of the default composite.
DIPLO_TERM = {"ARE": '"United Arab Emirates"', "SAU": '"Saudi Arabia"', "QAT": "Qatar", "TUR": "Turkey",
              "EGY": "Egypt", "ISR": "Israel", "IRN": "Iran", "MAR": "Morocco", "OMN": "Oman",
              "KWT": "Kuwait", "BHR": "Bahrain"}
DIPLO_THEMES = '(mediation OR mediator OR ceasefire OR negotiations OR "peace talks" OR evacuation OR "humanitarian corridor")'
UA = {"User-Agent": "me-soft-power-observatory/0.1 (contact: you@example.org)"}


def get(url, as_json=True, retries=3, timeout=90):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", errors="replace")
            if not as_json:
                return body
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                # GDELT answers rate limits with plain text, not JSON
                raise RuntimeError("not JSON: " + body[:160].replace("\n", " "))
        except Exception as e:  # rate limits and timeouts are common on GDELT
            last = e
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"{url[:90]}... failed after {retries} tries: {last}")


def warn(msg):
    # Shows as a yellow annotation on the GitHub Actions run page
    print(f"::warning::{msg}", flush=True)


def safe(label, fn, *args):
    try:
        return fn(*args)
    except Exception as e:
        warn(f"{label} skipped: {e}")
        return None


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


def _gdelt_series(base, qterm, mode, pillar, s, e):
    q = urllib.parse.urlencode({
        "query": qterm, "mode": mode, "format": "json",
        "startdatetime": s.strftime("%Y%m%d000000"), "enddatetime": e.strftime("%Y%m%d000000")})
    data = get(base + q, retries=2, timeout=45)
    series = data.get("timeline", [{}])[0].get("data", [])
    by_month = {}
    for pt in series:
        mo = f"{pt['date'][:4]}-{pt['date'][4:6]}"
        by_month.setdefault(mo, []).append(float(pt["value"]))
    return {(mo, pillar): sum(v) / len(v) for mo, v in by_month.items()}


# ---------- GDELT: media volume (share of all articles) and average tone ----------
def gdelt(iso3, start, end, need=("media_volume", "media_tone", "crisis_diplomacy")):
    _, _, term, _ = COUNTRIES[iso3]
    out = {}
    s, _ = month_bounds(start)
    _, e = month_bounds(end)
    base = "https://api.gdeltproject.org/api/v2/doc/doc?"
    queries = [(term, "timelinevol", "media_volume", True), (term, "timelinetone", "media_tone", True),
               (f"{DIPLO_TERM[iso3]} {DIPLO_THEMES}", "timelinevol", "crisis_diplomacy", False)]
    queries = [q for q in queries if q[2] in need]
    for qterm, mode, pillar, required in queries:
        if not required:
            # optional extra query: a failure here must not lose the country's media data
            try:
                out.update(_gdelt_series(base, qterm, mode, pillar, s, e))
            except Exception as err:
                warn(f"GDELT {iso3} crisis-diplomacy query skipped: {err}")
            time.sleep(25)
            continue
        q = urllib.parse.urlencode({
            "query": qterm, "mode": mode, "format": "json",
            "startdatetime": s.strftime("%Y%m%d000000"), "enddatetime": e.strftime("%Y%m%d000000")})
        data = get(base + q, retries=2, timeout=45)
        series = data.get("timeline", [{}])[0].get("data", [])
        by_month = {}
        for pt in series:  # daily points: {"date": "20250101T000000Z", "value": ...}
            mo = f"{pt['date'][:4]}-{pt['date'][4:6]}"
            by_month.setdefault(mo, []).append(float(pt["value"]))
        for mo, vals in by_month.items():
            out[(mo, pillar)] = sum(vals) / len(vals)
        time.sleep(25)  # GDELT limits shared servers hard; space requests well apart
    return out


# ---------- Wikimedia: monthly pageviews summed across language editions ----------
def wikipedia(iso3, start, end):
    _, _, _, titles = COUNTRIES[iso3]
    s, _ = month_bounds(start)
    _, after = month_bounds(end)
    e = date.fromordinal(after.toordinal() - 1)  # last day of the end month, so it counts in full
    total = {}
    for lang, title in titles.items():
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
               f"{lang}.wikipedia/all-access/user/{urllib.parse.quote(title)}/monthly/"
               f"{s.strftime('%Y%m%d')}00/{e.strftime('%Y%m%d')}00")
        try:
            items = get(url, retries=2).get("items", [])
        except Exception as err:
            warn(f"Wikipedia {lang}:{title} skipped: {err}")
            continue
        for it in items:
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
        for r in csv.DictReader(p.open(encoding="utf-8-sig")):
            v = (r.get("value") or "").replace(",", "").strip()
            if not v:
                continue  # blank cells are allowed: that month is simply missing
            try:
                out[(r["month"].strip(), r["iso3"].strip().upper(), pillar)] = float(v)
            except ValueError:
                warn(f"{path}: could not read value '{v}' for {r.get('month')} {r.get('iso3')}")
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

    manual = {**read_csv("data/tourism.csv", "tourism"), **read_csv("data/sport_events.csv", "sport_events"),
              **read_csv("data/aid.csv", "aid")}

    # GDELT rate-limits shared GitHub servers, so fetch it first, then retry
    # any country that failed after a pause (up to two extra passes).
    # GDELT refuses many requests from shared servers, so skip any country + pillar whose
    # series already runs to the end month in the existing data file; fetch only the rest.
    have_until = {}
    try:
        prev0 = json.loads(pathlib.Path(a.out).read_text(encoding="utf-8"))
        if not prev0.get("sample"):
            for r0 in prev0.get("rows", []):
                k = (r0["iso3"], r0["pillar"])
                have_until[k] = max(have_until.get(k, ""), r0["month"])
    except Exception:
        pass
    gd_pillars = ("media_volume", "media_tone", "crisis_diplomacy")
    need = {iso3: tuple(p for p in gd_pillars if have_until.get((iso3, p), "") < a.end) for iso3 in COUNTRIES}
    up_to_date = [i for i in COUNTRIES if not need[i]]
    if up_to_date:
        print(f"GDELT already up to date for: {', '.join(up_to_date)}", flush=True)
    media = {}
    todo = [i for i in COUNTRIES if need[i]]
    for attempt in range(4):
        if attempt:
            print(f"GDELT retry pass {attempt} for: {', '.join(todo)}", flush=True)
            time.sleep(180)
        failed = []
        for iso3 in todo:
            try:
                got = gdelt(iso3, a.start, a.end, need[iso3])
                media.setdefault(iso3, {}).update(got)
                missing = [p for p in need[iso3] if not any(k[1] == p for k in got)]
                if missing:
                    need[iso3] = tuple(missing)
                    raise RuntimeError(f"still missing {missing}")
            except Exception as e:
                print(f"GDELT {iso3} attempt {attempt + 1} failed: {e}", flush=True)
                failed.append(iso3)
                time.sleep(20)
        todo = failed
        if not todo:
            break
    for iso3 in todo:
        warn(f"GDELT {COUNTRIES[iso3][0]} not fetched this run; previous values kept if available")

    rows = []
    for iso3, (name, *_rest) in COUNTRIES.items():
        vals = {}
        vals.update(media.get(iso3, {}))
        vals.update(safe(f"Wikipedia {name}", wikipedia, iso3, a.start, a.end) or {})
        for mo in months(a.start, a.end):
            sci = safe(f"OpenAlex {name} {mo}", openalex, iso3, mo)
            if sci is not None:
                vals[(mo, "science")] = sci
        for (mo, ciso, pillar), v in manual.items():
            if ciso == iso3:
                vals[(mo, pillar)] = v
        for (mo, pillar), v in vals.items():
            if a.start <= mo <= a.end:
                rows.append({"month": mo, "iso3": iso3, "country": name, "pillar": pillar, "value": round(float(v), 4)})
        print(f"{name}: {len(vals)} values")

    # Keep earlier values for any country + pillar this run could not fetch
    # (e.g. GDELT refusing requests), so one bad run never wipes good data.
    prev_path = pathlib.Path(a.out)
    if prev_path.exists():
        try:
            prev = json.loads(prev_path.read_text(encoding="utf-8"))
            if not prev.get("sample"):
                have = {(r["iso3"], r["pillar"]) for r in rows}
                kept = [r for r in prev.get("rows", [])
                        if (r["iso3"], r["pillar"]) not in have and a.start <= r["month"] <= a.end]
                if kept:
                    rows.extend(kept)
                    print(f"Kept {len(kept)} earlier values for: "
                          f"{sorted({(r['iso3'], r['pillar']) for r in kept})}")
        except Exception as e:
            warn(f"Could not read previous data file: {e}")

    if not rows:
        print("::error::No data was fetched from any source; keeping the existing data file.")
        raise SystemExit(1)
    by_pillar = {}
    for r in rows:
        by_pillar[r["pillar"]] = by_pillar.get(r["pillar"], 0) + 1
    print("Rows per pillar:", by_pillar)

    code = pathlib.Path(__file__).read_text(encoding="utf-8")
    meta = [{"label": "observatory_pipeline.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Window", "value": f"{a.start} to {a.end}"}]
    pathlib.Path(a.out).write_text(json.dumps({"sample": False, "generated": date.today().isoformat(), "rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {a.out}")


if __name__ == "__main__":
    main()
