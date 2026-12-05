# At Ease fares

Daily starting fares (per Sailor, two sharing, incl. taxes and fees) from Virgin Voyages' public voyage search, used by the sailing tables on ateasetravel.co.

## Premium lines (suite fares)

`build_premium.py` writes `fares-celebrity.json`, `fares-explora.json`, `fares-rcyc.json`, `fares-fourseasons.json` and `fares-scenic.json` from each line's own public booking data: the lowest suite fare for every upcoming sailing. Run `python3 build_premium.py fares-premium.json` (the combined file is not committed).
