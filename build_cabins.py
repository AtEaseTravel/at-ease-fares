"""Daily Virgin Voyages fares by cabin type, for the voyage quiz and the trip budget calculator on ateasetravel.co.

Reads Virgin's public find-a-voyage search once per cabin type and party size (12 page loads in all) and writes
fares-cabins.json:
  updated  US Eastern date of the run
  metas    cabin types, in the order used in every fare list
  sail     voyageId -> [packageCode, startDate, [fare x5 for two sailors], [fare x5 solo], [taxes for two, taxes solo]]
           Fares are the cabin total as Virgin shows it, taxes and fees INCLUDED. 0 means that cabin type was not on sale.
  pkg      packageCode -> [name, nights, departure city, arrival city, port days, region, trip type, [[day, portCode, portName, country]...]]
If Virgin can't be read, or the result looks wrong, the existing file is left untouched and the script exits with code 1.
"""
import re, json, subprocess, datetime, sys, os, time
os.environ['TZ'] = 'America/New_York'; time.tzset()
OUT = sys.argv[1] if len(sys.argv) > 1 else 'fares-cabins.json'
METAS = ['INSIDER', 'SEA VIEW', 'SEA TERRACE', 'ROCKSTAR SUITES', 'MEGA ROCKSTAR']
today = datetime.date.today()
end = (today.replace(day=1) + datetime.timedelta(days=31 * 31)).replace(day=1)   # about 2.5 years out, like build_fares.py
BASE = ('https://www.virginvoyages.com/book/voyage-planner/find-a-voyage?cabins=1&currencyCode=USD'
        f'&fromDate={today}&toDate={end}')
SAIL = re.compile(r'\{"id":"([A-Z]{2}\d{6}[0-9A-Z]+)","packageCode":"([0-9A-Z]+)","startDate":"(\d{4}-\d\d-\d\d)","endDate":"[\d-]+",'
                  r'"startingPrice":\{"amount":(\d+),"taxAmount":(\d+),"currencyCode":"USD"(?:,"originalAmount":\d+)?'
                  r'(?:,"minPricedCategoryCode":"\w+","minPricedGenericCategoryCode":"([A-Z ]+)")?')

def get(url):
    for attempt in range(3):
        h = subprocess.run(['curl', '-sL', '--max-time', '90', '-A', 'Mozilla/5.0', url], capture_output=True, text=True).stdout
        h = h.replace('\\\\\\"', '"').replace('\\"', '"')
        if '"sailingList"' in h: return h
        time.sleep(4)
    return ''

def sailings(h):
    return [(m.group(1), m.group(2), m.group(3), int(m.group(4)), int(m.group(5)), m.group(6)) for m in SAIL.finditer(h)]

def fail(msg):
    print('fares-cabins: NOT written:', msg, file=sys.stderr); sys.exit(1)

sail, tax, base_min, pages = {}, {}, {}, {}
for n in (2, 1):
    h = get(BASE + f'&sailors={n}'); pages[n] = h
    rows = sailings(h)
    if len(rows) < 200: fail(f'only {len(rows)} sailings read for {n} sailor(s)')
    for vid, pkg, sd, amt, tx, meta in rows:
        s = sail.setdefault(vid, [pkg, sd, [0] * 5, [0] * 5, [0, 0]])
        s[4][0 if n == 2 else 1] = tx
        if meta in METAS and (vid, n) not in base_min: base_min[(vid, n)] = (amt, meta)
    time.sleep(1)
    for i, meta in enumerate(METAS):
        rows = sailings(get(BASE + f'&sailors={n}&metaType=' + meta.replace(' ', '%20')))
        hit = 0
        for vid, pkg, sd, amt, tx, m in rows:
            if m != meta or vid not in sail: continue      # the page also repeats unfiltered suggestions; keep exact matches only
            lst = sail[vid][2 if n == 2 else 3]
            if not lst[i] or amt < lst[i]: lst[i] = amt; hit += 1
        print(n, meta, len(rows), hit, file=sys.stderr)
        if i < 3 and hit < 100: fail(f'{meta} for {n} sailor(s) matched only {hit} sailings')
        time.sleep(1)

# every sailing's unfiltered starting price must equal the lowest cabin-type price found for it
bad = 0
for (vid, n), (amt, meta) in base_min.items():
    lst = sail[vid][2 if n == 2 else 3]; got = [x for x in lst if x]
    if not got or min(got) != amt:
        bad += 1
        i = METAS.index(meta)
        if not lst[i] or amt < lst[i]: lst[i] = amt       # trust Virgin's own starting price for its own cabin type
if bad > len(base_min) * 0.05: fail(f'{bad} of {len(base_min)} starting prices disagree with the cabin-type prices')
sail = {k: v for k, v in sail.items() if any(v[2]) or any(v[3])}

# package facts (name, nights, ports) from both pages, so a sailing with only a solo cabin left still gets its ports
h = pages[2] + pages[1]; pkg = {}
PK = re.compile(r'\{"packageCode":"([0-9A-Z]+)","packageName":"((?:[^"\\]|\\.)*)","startingPrice":\{[^}]*\},"region":"([^"]*)","duration":(\d+)')
for m in PK.finditer(h):
    code = m.group(1)
    if code in pkg: continue
    seg = h[m.end():m.end() + 200000]
    nxt = PK.search(seg); seg = seg[:nxt.start()] if nxt else seg
    tt = re.search(r'"tripType":"([^"]*)"', seg)
    pm = re.search(r'"ports":\[(.*?)\],"duration"', seg, re.S)
    ports = [(int(d), c, json.loads('"' + nm + '"'), json.loads('"' + co + '"')) for c, nm, co, d in
             re.findall(r'\{"code":"([A-Z0-9]+)","name":"((?:[^"\\]|\\.)*)","countryName":"((?:[^"\\]|\\.)*)","day":(\d+)\}', pm.group(1))] if pm else []
    if not ports: continue
    def city(nm): return nm.split(',')[0].strip()
    mid = ports[1:-1]
    days = len({d for d, c, nm, co in mid if 'Cruising' not in nm})
    pkg[code] = [json.loads('"' + m.group(2) + '"'), int(m.group(4)), city(ports[0][2]), city(ports[-1][2]), days,
                 m.group(3), tt.group(1) if tt else '', [list(p) for p in ports]]
missing = sorted({v[0] for v in sail.values()} - set(pkg))
if len(missing) > 5: fail(f'{len(missing)} packages have no itinerary data: {missing[:8]}')

prev = 0
try: prev = json.load(open(OUT)).get('count', 0)
except Exception: pass
if len(sail) < 200 or (prev and len(sail) < prev * 0.8): fail(f'{len(sail)} sailings, previous file had {prev}')
out = {'updated': today.isoformat(),
       'source': "virginvoyages.com find-a-voyage: cabin total per cabin type as shown, taxes and fees included; 0 = not on sale",
       'metas': METAS, 'count': len(sail), 'sail': dict(sorted(sail.items(), key=lambda kv: (kv[1][1], kv[0]))), 'pkg': dict(sorted(pkg.items()))}
json.dump(out, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(sail), 'sailings,', len(pkg), 'packages,', bad, 'starting-price corrections', 'missing pkg:', missing)
