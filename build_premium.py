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


def keep(s):
    return s["suite"] and s["date"] >= TODAY.isoformat()


# ---------------- Celebrity ----------------
def celebrity():
    q = ("query($filters:String,$pagination:CruiseSearchPagination){cruiseSearch(filters:$filters,pagination:$pagination)"
         "{results{total cruises{id masterSailing{itinerary{name totalNights destination{name} departurePort{name} ship{name}}} "
         "sailings{id sailDate stateroomClassPricing{stateroomClass{id} price{value}}}}}}}")
    hdr = ["brand: C", "content-type: application/json"]
    out, skip = [], 0
    while True:
        d = jcurl("https://www.celebritycruises.com/cruises/graph",
                  {"query": q, "variables": {"filters": "", "pagination": {"count": 100, "skip": skip}}}, hdr)
        res = d["data"]["cruiseSearch"]["results"]
        for c in res["cruises"]:
            it = c["masterSailing"]["itinerary"]
            for s in c.get("sailings") or []:
                p = {x["stateroomClass"]["id"]: (x["price"] or {}).get("value") for x in s["stateroomClassPricing"]}
                row = {"id": s["id"], "date": s["sailDate"], "ship": it["ship"]["name"], "name": it["name"],
                       "nights": it["totalNights"], "from": (it.get("departurePort") or {}).get("name"),
                       "region": (it.get("destination") or {}).get("name"),
                       "suite": round(p["DELUXE"]) if p.get("DELUXE") else None,
                       "balcony": round(p["BALCONY"]) if p.get("BALCONY") else None}
                if keep(row):
                    out.append(row)
        skip += 100
        if skip >= res["total"]:
            break
    return {"name": "Celebrity Cruises", "suiteLabel": "The Retreat suites",
            "basis": "per person, two sharing, including taxes and fees", "sailings": out}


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
                   "region": a.get("ec_prd_destinationname_ga"),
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
                                 (h.get("endCityNames") or [None])[0])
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
            nm = names.get(str(x.get("tourId")), (None, None, None))
            try:
                nights = (datetime.date.fromisoformat(x["returnDate"][:10]) - datetime.date.fromisoformat(x["departureDate"][:10])).days
            except Exception:
                nights = None
            row = {"id": x["departureCode"], "date": x["departureDate"][:10], "ship": None, "name": nm[0],
                   "nights": nights, "from": nm[1], "to": nm[2], "line": x.get("productLine"),
                   "region": x.get("productDestination"), "book": x.get("bookNowLink"),
                   "suite": round(br) if br else None}
            if keep(row) and row["line"] in ("River Cruising", "Ocean Cruising"):
                out.append(row)
        cursor = (d.get("meta") or {}).get("cursor")
        if not cursor or not d.get("items"):
            break
    return {"name": "Scenic", "suiteLabel": "suites",
            "basis": "per person, two sharing, as shown on Scenic's site", "sailings": out}


def main(path):
    res = {"updated": TODAY.isoformat(), "source": "Each line's own public booking site", "lines": {}}
    for key, fn in [("celebrity", celebrity), ("explora", explora), ("rcyc", rcyc),
                    ("fourseasons", fourseasons), ("scenic", scenic)]:
        try:
            ln = fn()
            ln["sailings"].sort(key=lambda s: (s["date"], s["suite"]))
            ln["count"] = len(ln["sailings"])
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
        small["sailings"] = [{k: v for k, v in s.items() if v is not None and k not in ("book",)} for s in ln["sailings"]]
        json.dump({"updated": res["updated"], "line": key, **small},
                  open(os.path.join(d, "fares-%s.json" % key), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fares-premium.json")
