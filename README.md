# At Ease fares

Daily starting fares (per Sailor, two sharing, incl. taxes and fees) from Virgin Voyages' public voyage search, used by the sailing tables on ateasetravel.co.

## Premium lines (ocean: suite fares; river: lowest cabin and lowest suite)

`build_premium.py` writes `fares-celebrity.json`, `fares-celebrityriver.json`, `fares-explora.json`, `fares-rcyc.json`, `fares-fourseasons.json`, `fares-scenic.json`, `fares-ama.json`, `fares-riverside.json` and `fares-viking.json` from each line's own public booking data: the lowest suite fare for every upcoming sailing, plus (river lines) `cabin`, the lowest fare in any open cabin. Run `python3 build_premium.py fares-premium.json` (the combined file is not committed).

## Per-cabin Virgin fares (quiz and cost calculator)

`build_cabins.py` writes `fares-cabins.json` from the same public Virgin voyage search: for every sailing on sale, the lowest listed total for each cabin type (Insider, Sea View, Sea Terrace, RockStar, Mega RockStar) for two Sailors and for one Sailor, incl. taxes and fees, with the tax amount listed separately, plus each package's name, nights, ports and day-by-day itinerary. `0` means that cabin type is not on sale. Run `python3 build_cabins.py fares-cabins.json`. The script exits with an error and leaves the previous file untouched when Virgin's data looks incomplete (fewer than 200 sailings, a cabin type missing, or a count well below the previous run).

Read on page load by /virgin-voyages-quiz and /virgin-voyages-cost. The quiz shows dollar fares only while `updated` is no more than 2 days old; otherwise it shows "See today's fare" links.
