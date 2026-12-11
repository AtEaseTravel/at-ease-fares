#!/usr/bin/env python3
"""At Ease Travel: daily suite-fare collector for premium lines.

Reads each line's own public booking data (the same data its website shows)
and writes fares-premium.json:
  {updated, lines: {<line>: {name, basis, count, sailings:[...]}}}
Each sailing: id, date (YYYY-MM-DD), ship, name, nights, from (port), to,
suite (lowest suite fare, whole USD), plus line-specific extras.
Usage: python3 build_premium.py fares-premium.json
"""
import json, subprocess, sys, datetime, re
from zoneinfo import ZoneInfo

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
TODAY = datetime.datetime.now(ZoneInfo("America/New_York")).date()


def curl(url, data=None, headers=(), jar=None):
    cmd = ["curl", "-s", "--max-time", "90", "-A", UA, url]
    for h in headers:
        cmd += ["-H", h]
    if jar:
        cmd += ["-b", jar, "-c", jar]
    if data is not None:
        cmd += ["--data-binary", data if isinstance(data, str) else json.dumps(data)]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    return out


def jcurl(*a, **k):
    for _ in range(3):
        try:
            return json.loads(curl(*a, **k))
        except Exception:
            continue
    raise RuntimeError("bad json from %s" % a[0])


SEA = re.compile(r"cruising|at sea|sailing time|sea day|scenic cruising|crossing|marina day|beach day|day at sea|international date line", re.I)


def portcount(names, *ends):
    """Distinct real ports of call, not counting sea days or the embark/disembark ports."""
    skip = {(e or "").split(",")[0].split("(")[0].strip().lower() for e in ends if e}
    seen = set()
    for n in names:
        k = str(n or "").split(",")[0].split("(")[0].strip().lower()
        if k and not SEA.search(k) and k not in skip:
            seen.add(k)
    return len(seen)


def pct(vals, v, low_is_good):
    """Share of values this one beats (0..1)."""
    if len(vals) < 2:
        return 0.5
    better = sum(1 for x in vals if (x > v if low_is_good else x < v))
    return better / (len(vals) - 1)


def picks(sailings, f="suite"):
    """Four daily picks from one line's sailings (every rule uses only the line's own published fares)."""
    up = [s for s in sailings if s.get(f) and s.get("nights")]
    if not up:
        return {}
    for s in up:
        s["pn"] = s[f] / s["nights"]
    out, used = {}, set()
    W = "suite fare" if f == "suite" else "fare"

    def take(key, s, why):
        if s:
            out[key] = {"id": s["id"], "why": why}
            used.add(s["id"])
            same.add((s.get("name"), s["date"]))

    same = set()
    for s in up:
        s["_dup"] = lambda s=s: (s.get("name"), s["date"]) in same

    lo = min(up, key=lambda s: (s[f], s["date"]))
    take("lowest", lo, "The lowest %s on any upcoming sailing." % W)
    week = [s for s in up if s["nights"] >= 7 and s["id"] not in used and not s["_dup"]()] or [s for s in up if s["id"] not in used and not s["_dup"]()]
    if week:
        bv = min(week, key=lambda s: (s["pn"], s["date"]))
        take("value", bv, "The lowest %s per night on a voyage of a week or longer." % W)
    # best suite deal: furthest below the usual fare for the same voyage on other dates
    groups = {}
    for s in up:
        groups.setdefault((s.get("grp") or s.get("name"), s.get("ship"), s["nights"]), []).append(s)
    best, gap = None, 0
    for g in groups.values():
        if len(g) < 3:
            continue
        fares = sorted(x[f] for x in g)
        med = fares[len(fares) // 2]
        for x in g:
            if x["id"] in used or x["_dup"]():
                continue
            d = 1 - x[f] / med
            if d > gap:
                best, gap, bmed = x, d, med
    if best and gap >= 0.08:
        take("deal", best, "%d%% under the usual %s for this voyage on its other dates." % (round(gap * 100), W))
        out["deal"]["usual"] = round(bmed)
    # best of the best: strongest mix of nightly price, ports and time on board, a week or longer
    pool = [s for s in up if s["nights"] >= 7 and s["id"] not in used and not s["_dup"]()]
    if pool:
        pns = [s["pn"] for s in pool]; nts = [s["nights"] for s in pool]
        has_ports = any(s.get("ports") for s in pool)
        pts = [s.get("ports", 0) for s in pool]
        def score(s):
            if has_ports:
                return 0.5 * pct(pns, s["pn"], True) + 0.3 * pct(pts, s.get("ports", 0), False) + 0.2 * pct(nts, s["nights"], False)
            return 0.6 * pct(pns, s["pn"], True) + 0.4 * pct(nts, s["nights"], False)
        bb = max(pool, key=lambda s: (score(s), -s["pn"]))
        take("best", bb, "The strongest mix of nightly price, ports and time on board right now.")
    for s in up:
        s.pop("pn", None); s.pop("_dup", None)
    return out


def keep(s):
    return (s.get("suite") or s.get("cabin")) and s["date"] >= TODAY.isoformat()


# ---------------- Celebrity ----------------
CEL_RIVER = {"Celebrity Compass", "Celebrity Seeker", "Celebrity Wanderer", "Celebrity Roamer"}
_cel = {}


def celebrity_all():
    if "rows" not in _cel:
        _cel["rows"] = celebrity_raw()
    return _cel["rows"]


def celebrity():
    rows = [dict(r) for r in celebrity_all() if not r["river"] and r.get("suite")]
    for r in rows:
        r.pop("river")
    return {"name": "Celebrity Cruises", "suiteLabel": "The Retreat suites",
            "basis": "per person, two sharing, including taxes and fees", "sailings": rows}


def celebrityriver():
    rows = [dict(r) for r in celebrity_all() if r["river"]]
    for r in rows:
        r.pop("river"); r.pop("balcony", None)
    return {"name": "Celebrity River Cruises", "suiteLabel": "river suites",
            "basis": "per person, two sharing, including taxes and fees", "sailings": rows}


def celebrity_raw():
    q = ("query($filters:String,$pagination:CruiseSearchPagination){cruiseSearch(filters:$filters,pagination:$pagination)"
         "{results{total cruises{id masterSailing{itinerary{name totalNights destination{name} departurePort{name} ship{name} days{ports{port{name}}}}} "
         "sailings{id sailDate stateroomClassPricing{stateroomClass{id} price{value}}}}}}}")
    hdr = ["brand: C", "content-type: application/json"]
    out, skip = [], 0
    while True:
        d = jcurl("https://www.celebritycruises.com/cruises/graph",
                  {"query": q, "variables": {"filters": "", "pagination": {"count": 100, "skip": skip}}}, hdr)
        res = d["data"]["cruiseSearch"]["results"]
        for c in res["cruises"]:
            it = c["masterSailing"]["itinerary"]
            cports = [pp["port"]["name"] for dday in (it.get("days") or []) for pp in (dday.get("ports") or []) if pp.get("port")]
            for s in c.get("sailings") or []:
                p = {x["stateroomClass"]["id"]: (x["price"] or {}).get("value") for x in s["stateroomClassPricing"]}
                row = {"id": s["id"], "date": s["sailDate"], "ship": it["ship"]["name"], "name": it["name"],
                       "nights": it["totalNights"], "from": (it.get("departurePort") or {}).get("name"),
                       "region": (it.get("destination") or {}).get("name"), "ports": portcount(cports, (it.get("departurePort") or {}).get("name")),
                       "suite": round(p["DELUXE"]) if p.get("DELUXE") else None,
                       "balcony": round(p["BALCONY"]) if p.get("BALCONY") else None,
                       "cabin": round(min(v for v in p.values() if v)) if any(p.values()) else None,
                       "river": bool(set(p) & {"RIVER_VIEW", "RIVER_INFINITE"}) or it["ship"]["name"] in CEL_RIVER}
                if keep(row):
                    out.append(row)
        skip += 100
        if skip >= res["total"]:
            break
    return out


# ---------------- Explora Journeys ----------------
def explora():
    jar = "/tmp/ex_jar.txt"
    open(jar, "w").close()
    h = ["content-type: application/json", "accept: application/json"]
    curl("https://explorajourneys.com/bin/b2c/usercheck?state=%2Fus%2Fen%2Ffind-your-journey", "{}", h, jar)
    tok = json.loads(curl("https://explorajourneys.com/bin/coveo/auth/token", "{}", h, jar))["accessToken"]
    url = ("https://explorajourneysproduction1ianvud5y.org.coveo.com/rest/organizations/"
           "explorajourneysproduction1ianvud5y/commerce/v2/search")
    out, page = [], 0
    while True:
        body = {"query": "", "trackingId": "explorajourneys_us",
                "context": {"user": {}, "view": {"url": "https://explorajourneys.com"}, "capture": False, "cart": [],
                            "source": ["@coveo/headless@3.51.4"], "custom": {"searchOrigin": "search", "priceDoubleSelling": 0}},
                "language": "en", "country": "us", "currency": "USD", "page": page, "perPage": 100, "facets": []}
        d = jcurl(url, body, ["content-type: application/json", "Authorization: Bearer " + tok])
        prods = d.get("products") or []
        for p in prods:
            a = p.get("additionalFields") or {}
            code = a.get("ec_prd_lowest_fare_code")
            price = a.get("ec_prd_price_double_%s_sellingprice" % code) if code else None
            row = {"id": p.get("ec_product_id") or a.get("ec_product_id"),
                   "date": (a.get("ec_prd_start_date_day") or "")[:10], "ship": (a.get("ec_prd_ship_name") or "").title().replace("Iii", "III").replace("Ii", "II").replace("Iv", "IV").replace("Vi", "VI"),
                   "name": p.get("ec_name"), "nights": int(a.get("ec_prd_duration_days") or 0) or None,
                   "from": a.get("ec_prd_start_port"), "to": a.get("ec_prd_end_port"),
                   "region": a.get("ec_prd_destinationname_ga"), "grp": p.get("ec_item_group_id"),
                   "ports": portcount(a.get("ec_prd_intermediate_ports_names") or [], a.get("ec_prd_start_port"), a.get("ec_prd_end_port")),
                   "suite": round(price) if price else None}
            if keep(row):
                out.append(row)
        page += 1
        tp = (d.get("pagination") or {}).get("totalPages")
        if not prods or (tp and page >= tp) or page > 30:
            break
    return {"name": "Explora Journeys", "suiteLabel": "Ocean Terrace suites",
            "basis": "per guest, two sharing, as shown on Explora's site", "sailings": out}


# ---------------- Ritz-Carlton Yacht Collection ----------------
def rcyc():
    d = jcurl("https://api.ritzcarltonyachtcollection.com/rcyc-yachtsearch/api/criteria-result?countryCode=US&page=0&size=1000")
    out = []
    for v in d["data"]["voyages"]:
        row = {"id": v["voyageId"], "date": v["voyageStartDate"][:10], "ship": v["yachtName"].title(),
               "name": v["voyageName"], "nights": v.get("nights"), "from": v.get("voyageEmbarkPort"),
               "to": v.get("voyageDisembarkPort"), "region": v.get("voyageRegionExpansion"),
               "ports": portcount(v.get("ports") or [], v.get("voyageEmbarkPort"), v.get("voyageDisembarkPort")),
               "suite": round(v["startingPrice"]) if v.get("startingPrice") and v.get("suiteAvailability", 1) else None}
        if keep(row):
            out.append(row)
    return {"name": "The Ritz-Carlton Yacht Collection", "suiteLabel": "Terrace suites",
            "basis": "per person, two sharing, cruise only", "sailings": out}


# ---------------- Four Seasons Yachts ----------------
def fourseasons():
    d = jcurl("https://www.fourseasonsyachts.com/api/voyage", {"keyId": "search-data"},
              ["content-type: application/json", "accept: application/json"])
    items = d if isinstance(d, list) else (d.get("data") or d.get("items") or [])
    out = []
    for x in items:
        for it in x.get("itineraries") or []:
            if it.get("waitList"):
                continue
            row = {"id": it["voyageId"], "date": it["fromDate"][:10], "ship": it.get("ship") or x.get("vesselName"),
                   "name": re.sub(r"\*", "", x.get("title") or x.get("voyage") or ""), "nights": it.get("sailDays"),
                   "from": (it.get("fromPort") or {}).get("name"), "to": (it.get("toPort") or {}).get("name"),
                   "ports": portcount(x.get("sailActivities") or [], (it.get("fromPort") or {}).get("name"), (it.get("toPort") or {}).get("name")),
                   "region": (x.get("parentRegion") or [x.get("region") or ""])[0].replace("-", " ").title().replace(" And ", " & "), "slug": x.get("slug"),
                   "suite": round(it["price"]) if it.get("price") else None}
            if keep(row):
                out.append(row)
    return {"name": "Four Seasons Yachts", "suiteLabel": "suites",
            "basis": "per suite, as shown on Four Seasons' site", "sailings": out}


# ---------------- Scenic ----------------
MS = "https://ms-613097ef3fb2-33406.fra.meilisearch.io/multi-search"
MSKEY = "7df54e388378a7c61b567488aebcc807c2356c0de6dc039b97aad865622c8666"  # public browser search key from scenic.cruises


def scenic():
    names = {}
    off = 0
    while True:
        d = jcurl(MS, {"queries": [{"indexUid": "scenic-tours", "q": "", "filter": "market = USA",
                                     "limit": 500, "offset": off}]},
                  ["content-type: application/json", "Authorization: Bearer " + MSKEY])
        hits = d["results"][0]["hits"]
        for h in hits:
            for r in h.get("referenceIds") or []:
                names[str(r)] = ((h.get("names") or [None])[0], (h.get("startCityNames") or [None])[0],
                                 (h.get("endCityNames") or [None])[0], (h.get("ships") or [None])[0])
        off += 500
        if len(hits) < 500:
            break
    out, cursor = [], None
    for _ in range(100):
        u = "https://scenic.cruises/api/scenic-catalog/v1/departures?market=usa&brand=st&pageSize=100"
        if cursor:
            u += "&cursor=" + cursor
        d = jcurl(u)
        for x in d.get("items") or []:
            if not x.get("isAvailable"):
                continue
            br = (x.get("bestRate") or {}).get("displayPrice")
            nm = names.get(str(x.get("tourId")), (None, None, None, None))
            try:
                nights = (datetime.date.fromisoformat(x["returnDate"][:10]) - datetime.date.fromisoformat(x["departureDate"][:10])).days
            except Exception:
                nights = None
            row = {"id": x["departureCode"], "date": x["departureDate"][:10], "ship": nm[3] if x.get("productLine") == "Ocean Cruising" else None, "grp": str(x.get("tourId")), "name": nm[0],
                   "nights": nights, "from": nm[1], "to": nm[2], "line": x.get("productLine"),
                   "region": x.get("productDestination"), "book": x.get("bookNowLink"),
                   "suite": round(br) if br else None, "cabin": round(br) if br else None}  # Scenic river ships are all-suite
            if keep(row) and row["line"] in ("River Cruising", "Ocean Cruising"):
                out.append(row)
        cursor = (d.get("meta") or {}).get("cursor")
        if not cursor or not d.get("items"):
            break
    return {"name": "Scenic", "suiteLabel": "suites",
            "basis": "per person, two sharing, as shown on Scenic's site", "sailings": out}


# ---------------- AmaWaterways ----------------
BLD = "https://cdn.builder.io/api/v3/content/%s?apiKey=eddad68ed57b4f8fb3d8a9411b32c38a&limit=100&offset=%d&includeUnpublished=false"
ALG = "https://5LKP67PRY2-dsn.algolia.net/1/indexes/amaSitesSearch/query"
ALGH = ["X-Algolia-Application-Id: 5LKP67PRY2", "X-Algolia-API-Key: 267892693e01cd8dd6369d966afdceb4"]  # public browser search key


def _d(v):
    return v.get("Default") if isinstance(v, dict) else v


def _ama_date(v):
    if isinstance(v, (int, float)):
        return datetime.datetime.fromtimestamp(v / 1000, datetime.timezone.utc).date()
    return datetime.date.fromisoformat(str(v)[:10])


def ama():
    hits = jcurl(ALG, {"params": "hitsPerPage=1000&query=&attributesToRetrieve=itineraryGroup,slug,region,dayCities,startPortCode,endPortCode&attributesToHighlight="}, ALGH)["hits"]
    grp = {h["objectID"]: h for h in hits if h.get("itineraryGroup")}
    ships, off = {}, 0
    while True:
        r = jcurl(BLD % ("ship", off) + "&fields=id,name")["results"]
        for x in r:
            ships[x["id"]] = re.sub(r"\s*\(.*$", "", x["name"]).strip()
        off += 100
        if len(r) < 100:
            break
    out, off = [], 0
    while True:
        r = jcurl(BLD % ("sail", off) + "&query.data.isEnabled=true&fields=id,data.cruiseCode,data.sailStrtDt,data.sailEndDt,data.ship,data.itineraryGroupList,data.categories,data.status")["results"]
        for x in r:
            d = x.get("data") or {}
            gl = [grp[i["itineraryGroup"]["id"]] for i in d.get("itineraryGroupList") or []
                  if (i.get("itineraryGroup") or {}).get("id") in grp]
            # a departure sold as a Christmas Markets sailing is listed under that theme's itinerary group
            g = next((h for h in gl if "christmas-markets" in (h.get("slug") or "")), gl[0] if gl else None)
            if not g or d.get("status") != "Active":
                continue
            suite, anyc = [], []
            for c in d.get("categories") or []:
                if not (c.get("availability") or {}).get("bookable"):
                    continue
                for pr in c.get("priceList") or []:
                    if pr.get("occupancyLevel") == "Double" and _d(pr.get("currency")) == "USD" and (_d(pr.get("saleAmount")) or 0) > 0:
                        anyc.append(_d(pr["saleAmount"]))
                        if c.get("deck") == "SUITE":
                            suite.append(_d(pr["saleAmount"]))
            try:
                a, b = _ama_date(d["sailStrtDt"]), _ama_date(d["sailEndDt"])
            except Exception:
                continue
            sp, ep = (g.get("startPortCode") or [None])[0], (g.get("endPortCode") or [None])[0]
            row = {"id": d.get("cruiseCode"), "date": a.isoformat(), "ship": ships.get((d.get("ship") or {}).get("id")),
                   "grp": g["objectID"], "name": g["itineraryGroup"], "nights": (b - a).days, "from": sp, "to": ep,
                   "region": g.get("region"), "ports": portcount(g.get("dayCities") or [], sp, ep),
                   "url": "https://www.amawaterways.com/" + g.get("slug", "").lstrip("/"),
                   "suite": round(min(suite)) if suite else None, "cabin": round(min(anyc)) if anyc else None}
            sl = " ".join(h.get("slug") or "" for h in gl)
            if "christmas-markets" in (g.get("slug") or ""):
                row["theme"] = "Christmas Markets"
            elif "taste-christmas" in sl:
                row["theme"] = "Taste of Christmas"
            if row["id"] and keep(row):
                out.append(row)
        off += 100
        if len(r) < 100 or off > 20000:
            break
    return {"name": "AmaWaterways", "suiteLabel": "suites",
            "basis": "per person, two sharing, cruise only, as shown on AmaWaterways' site", "sailings": out}


# ---------------- Riverside Luxury Cruises ----------------
RVS_SHIP = {"RVS-MZ": "Riverside Mozart", "RVS-RV": "Riverside Ravel", "RVS-DB": "Riverside Debussy", "RVS-MH": "Riverside Mahler"}
RVS_PORT = {"VIE": "Vienna", "BUD": "Budapest", "AVN": "Avignon", "PAS": "Passau", "LYO": "Lyon", "AMS": "Amsterdam",
            "BSL": "Basel", "BEG": "Belgrade", "FRA": "Frankfurt", "NUE": "Nuremberg", "GRG": "Giurgiu", "DUS": "Düsseldorf",
            "TRI": "Trier", "REG": "Regensburg", "ANR": "Antwerp", "BRU": "Brussels"}
RVS_RIVER = {"RHONE": "Rhône", "SAONE": "Saône"}


def riverside():
    body = {"dateFromVal": {"local": TODAY.isoformat() + "T00:00:00.0000"},
            "dateToVal": {"local": "%d-12-31T00:00:00.0000" % (TODAY.year + 3)},
            "minAvlResultVal": "OK", "minAvlResultCtgVal": "OK",
            "resParams": {"agencyIdVal": 264, "customerCounts": {"adults": 2}}}  # 264 = Riverside Cruises US (USD)
    L = jcurl("https://booking.riverside-cruises.com/touchb2c/rest/availability/pkgs?locale=en_US", body,
              ["content-type: application/json"])
    out = []
    for x in L:
        pk = x.get("pkg") or {}
        fares = [(c.get("perPersonPrice"), (c.get("ctgInfo") or {}).get("description")) for c in x.get("ctgsVal") or []
                 if c.get("currency") == "USD" and c.get("avlResultVal") == "OK" and (c.get("perPersonPrice") or 0) > 0]
        if not fares:
            continue
        lo = min(fares)
        rivers = [RVS_RIVER.get(r, r.title()) for r in pk.get("destinationsVal") or []]
        row = {"id": pk.get("pkgCode"), "date": x["startDateVal"]["local"][:10], "ship": RVS_SHIP.get(x.get("ship"), x.get("ship")),
               "name": pk.get("pkgName"), "nights": int(x.get("sailLengthVal") or 0) or None,
               "from": RVS_PORT.get(x.get("locFrom"), x.get("locFrom")), "to": RVS_PORT.get(x.get("locTo"), x.get("locTo")),
               "region": " & ".join(rivers) or None, "cat": lo[1], "suite": round(lo[0]), "cabin": round(lo[0])}  # Riverside ships are all-suite
        if row["id"] and keep(row):
            out.append(row)
    return {"name": "Riverside Luxury Cruises", "suiteLabel": "suites",
            "basis": "per person, two sharing, as shown on Riverside's booking site", "sailings": out}


# ---------------- Viking (river) ----------------
VIK = "https://www.vikingrivercruises.com"
VIK_IDS = ("asia/magnificent-mekong asia/wonders-of-india-i asia/wonders-of-india-ii egypt/grand-nile-journey-i egypt/grand-nile-journey-ii "
           "egypt/pharaohs-pyramids europe/capitals-of-eastern-europe europe/castles-vineyards-and-villages europe/chateaux-rivers-wine "
           "europe/christmas-along-the-elbe europe/christmas-in-germany europe/christmas-main-moselle europe/christmas-on-the-danube "
           "europe/christmas-on-the-rhine europe/christmas-on-the-rhine-and-main europe/christmas-rhine-moselle "
           "europe/christmastime-in-paris-and-normandy europe/cities-light europe/danube-christmas-delights europe/danube-waltz "
           "europe/elegant-elbe europe/european-sojourn europe/frances-finest europe/grand-european-tour "
           "europe/grand-european-tour-at-christmas europe/holland-and-belgium europe/holland-belgium-at-christmas "
           "europe/london-paris-d-day europe/lyon-provence europe/lyon-provence-and-the-rhineland "
           "europe/oberammergau-innsbruck-and-the-rhine europe/oberammergau-the-passion-play europe/oberammergau-with-salzburg "
           "europe/paris-heart-normandy europe/paris-swiss-alps europe/passage-eastern-europe europe/portugals-river-gold "
           "europe/rhine-and-main-explorer europe/rhine-getaway europe/rhine-main-and-danube-odyssey europe/romantic-danube "
           "europe/tulips-windmills").split()
VIK_REGION = {"europe": "Europe", "asia": "Asia", "egypt": "Egypt", "mississippi": "Mississippi"}


def viking():
    jar = "/tmp/vik_jar.txt"
    open(jar, "w").close()
    page = curl(VIK + "/search-cruises/index.html", jar=jar)
    ids = sorted(set(re.findall(r"cruise-destinations/([a-z-]+/[a-z0-9-]+)/\d{4}-[a-z0-9-]+/index\.html", page))) or VIK_IDS
    m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page)
    if not m:
        lk = re.search(r"cruise-destinations/[a-z-]+/[a-z0-9-]+/\d{4}-[a-z0-9-]+/", page)
        page = curl(VIK + "/" + (lk.group(0) if lk else "cruise-destinations/europe/rhine-getaway/2027-basel-amsterdam/") + "pricing.html", jar=jar)
        m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page)
    tok = m.group(1)
    best = {}
    for path in ids:
        reg, cid = path.split("/")
        try:
            d = jcurl(VIK + "/Core/DnPCruiseFullInfo?v=11",
                      '{ "cruiseId": "%s", "parameters": "", "offerCode": "" }' % cid,
                      ["content-type: application/json; charset=utf-8", "RequestVerificationToken: " + tok], jar=jar)
        except Exception:
            continue
        for c in d.get("cruises") or []:
            fares = [s.get("lowestCruisePrice") for s in c.get("stateroomSummary") or [] if s.get("typeName") == "suite" and (s.get("lowestCruisePrice") or 0) > 0]
            allf = [s.get("lowestCruisePrice") for s in c.get("stateroomSummary") or [] if (s.get("lowestCruisePrice") or 0) > 0]
            if not allf or c.get("cruiseType") not in (None, "river"):
                continue
            ds = c["DepartureDateString"]
            a = datetime.date(int(ds[:4]), int(ds[4:6]), int(ds[6:8]))
            nights = None
            mm = re.search(r"-\s*([A-Z][a-z]{2})\s+(\d+)", c.get("cruiseDuration") or "")
            if mm:
                e = datetime.datetime.strptime("%s %s %d" % (mm.group(1), mm.group(2), a.year), "%b %d %Y").date()
                if e < a:
                    e = e.replace(year=a.year + 1)
                nights = (e - a).days
            fr, to = ((c.get("cruiseDirection") or "") + " to ").split(" to ")[:2]
            row = {"id": c.get("PackageCode"), "date": a.isoformat(), "ship": c.get("shipType"), "grp": cid,
                   "name": c.get("CruiseName"), "nights": nights, "from": fr or None, "to": to or None,
                   "region": VIK_REGION.get(reg, reg.title()),
                   "url": "%s/cruise-destinations/%s/%s/index.html" % (VIK, reg, cid), "suite": round(min(fares)) if fares else None, "cabin": round(min(allf))}
            if not row["id"] or not keep(row):
                continue
            k = (cid, row["date"], row["from"])
            if k not in best or row["cabin"] < best[k]["cabin"]:
                best[k] = row
    if not best:
        raise RuntimeError("no Viking fares")
    return {"name": "Viking River Cruises", "suiteLabel": "suites",
            "basis": "per person, two sharing, cruise only, as shown on Viking's site", "sailings": list(best.values())}


# ---------------- Christmas Market river sailings (2027-2029, built from the five river feeds) ----------------
XMAS_KW = re.compile(r"christmas|market|advent|holiday|festive|yule|twixmas|season'?s|merry|noel|new year|auld lang", re.I)
XMAS_RIV = [("Danube", r"danube|vienna|budapest|passau|nuremberg|regensburg|linz|wachau"),
            ("Rhine", r"rhine|basel|strasbourg|cologne|amsterdam|holland|belgium|switzerland"),
            ("Main", r"\bmain\b|w\u00fcrzburg|wurzburg|bamberg|frankfurt"),
            ("Moselle", r"moselle"), ("Elbe", r"elbe|dresden|prague"), ("Seine", r"seine|paris|normandy")]
RIVER_LINES = ("scenic", "celebrityriver", "ama", "riverside", "viking")


def xmas_river(s):
    t = " ".join(str(s.get(k) or "") for k in ("name", "region", "from", "to"))
    hit = [n for n, rx in XMAS_RIV if re.search(rx, t, re.I)]
    if "Main" in hit and "Rhine" in hit:
        return "Main & Rhine"
    if "Danube" in hit and "Main" in hit:
        return "Danube & Main"
    if "Moselle" in hit:
        return "Rhine & Moselle"
    return hit[0] if hit else None


def xmas_sailings(key, ln):
    out = []
    for s in ln.get("sailings") or []:
        if key == "scenic" and s.get("line") != "River Cruising":
            continue
        y, m, d = int(s["date"][:4]), int(s["date"][5:7]), int(s["date"][8:10])
        if not (2027 <= y <= 2029) or not ((m == 11 and d >= 12) or m == 12):
            continue
        riv = xmas_river(s)
        if not riv:
            continue
        # only sailings the line itself sells as Christmas or holiday sailings, starting before markets close (about Dec 23)
        if not (XMAS_KW.search(s.get("name") or "") or s.get("theme") == "Christmas Markets") or (m == 12 and d > 22):
            continue
        x = dict(s)
        x["region"] = riv
        if x.get("theme") == "Christmas Markets" and not XMAS_KW.search(x.get("name") or ""):
            x["name"] = x["name"] + " (Christmas Markets)"
        out.append(x)
    return out


def main(path):
    res = {"updated": TODAY.isoformat(), "source": "Each line's own public booking site", "lines": {}}
    for key, fn in [("celebrity", celebrity), ("celebrityriver", celebrityriver), ("explora", explora), ("rcyc", rcyc),
                    ("fourseasons", fourseasons), ("scenic", scenic),
                    ("ama", ama), ("riverside", riverside), ("viking", viking)]:
        try:
            ln = fn()
            ln["sailings"].sort(key=lambda s: (s["date"], s.get("cabin") or s.get("suite") or 0))
            F = "cabin" if key in RIVER_LINES else "suite"
            ln["count"] = len(ln["sailings"])
            pk = {}
            if key == "scenic":
                for lineName, tag in (("River Cruising", "river"), ("Ocean Cruising", "ocean")):
                    pk[tag] = picks([x for x in ln["sailings"] if x.get("line") == lineName], F)
            else:
                pk = picks(ln["sailings"], F)
            ln["picks"] = pk
            res["lines"][key] = ln
            print(key, ln["count"], file=sys.stderr)
        except Exception as e:  # keep yesterday's data for a line that fails
            print(key, "FAILED", e, file=sys.stderr)
            try:
                old = json.load(open(path))["lines"][key]
                old["stale"] = True
                res["lines"][key] = old
            except Exception:
                pass
    json.dump(res, open(path, "w"), separators=(",", ":"))
    import os
    d = os.path.dirname(os.path.abspath(path))
    for key, ln in res["lines"].items():
        small = dict(ln)
        small["sailings"] = [{k: v for k, v in s.items() if v is not None and k not in ("book", "url") and not (key == "viking" and k == "grp")} for s in ln["sailings"]]
        json.dump({"updated": res["updated"], "line": key, **small},
                  open(os.path.join(d, "fares-%s.json" % key), "w"), separators=(",", ":"))
        if key in RIVER_LINES:
            xs = xmas_sailings(key, small)
            json.dump({"updated": res["updated"], "line": "xmas-" + key, "name": ln.get("name"), "basis": ln.get("basis"),
                       "suiteLabel": ln.get("suiteLabel"), "sailings": xs, "count": len(xs), "picks": picks(xs, "cabin")},
                      open(os.path.join(d, "fares-xmas-%s.json" % key), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fares-premium.json")
