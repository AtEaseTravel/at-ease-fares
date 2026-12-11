# At Ease fares

Daily starting fares (per Sailor, two sharing, incl. taxes and fees) from Virgin Voyages' public voyage search, used by the sailing tables on ateasetravel.co.

## Premium lines (ocean: suite fares; river: lowest cabin and lowest suite)

`build_premium.py` writes `fares-celebrity.json`, `fares-celebrityriver.json`, `fares-explora.json`, `fares-rcyc.json`, `fares-fourseasons.json`, `fares-scenic.json`, `fares-ama.json`, `fares-riverside.json` and `fares-viking.json` from each line's own public booking data: the lowest suite fare for every upcoming sailing, plus (river lines) `cabin`, the lowest fare in any open cabin. Run `python3 build_premium.py fares-premium.json` (the combined file is not committed).
