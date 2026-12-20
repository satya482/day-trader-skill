---
name: nse-intraday
description: Screen NSE cash equities and identify intraday long opening-range breakouts for paper review.
---

# NSE intraday

Use this folder as working directory with Python 3.10+. Use only these NSE scripts. US skills in the upstream repository are independent.

1. Confirm the latest completed normal NSE session and the intended trading day on the exchange calendar. Skip holidays and special sessions. Refresh before each trading day.
2. Use TheWrap custom_scan for India, separately for exchange nse and both, with mcap > 1000 in crore. Combine and deduplicate by ticker. Retrieve all rows in smaller cap bands if needed and verify counts, units and dates. Save data/caps.csv with header date,symbol,mcap_inr using YYYY-MM-DD and raw rupees. Create data/ first.
3. Run python fetch.py YYYY-MM-DD 20 using that completed date. Confirm downloaded dates cover all 20 trading sessions. Verify any skipped dates before continuing. Run python screen.py 20. This writes universe.csv and data/unmatched.txt. The ADR window can change if both commands use the desired history length (fetch at least 10 days).
4. Require close > ₹30, market cap > ₹1,000 crore, mean of 100 × (high − low) / low ≥ 2.7% over 20 sessions and average NSE turnover ≥ ₹10 crore over 10 sessions. Use the last completed close for price. Report exclusions and date. Only EQ rows enter setup review. Confirm current series, broker MIS eligibility, liquidity and restrictions separately.
5. Use scanner.py for long and short paper signals. Run the commands below from the repo root. The older intraday.py is a separate long-only baseline. Refresh the universe first. Check that data/sessions.txt lists the ten most recent regular trading dates ending immediately before the scan date. The date guard alone cannot detect every stale snapshot.

## Running the scanner

Install the Kite Connect Python client and run the offline tests.

    python -m pip install -r requirements-nse.txt
    python -m unittest test_nse test_scanner

For live polling, supply KITE_API_KEY and KITE_ACCESS_TOKEN through the runtime's secret manager. Use an active Kite Connect session with historical data access. Never paste credentials into chat or commit them. A connected chat account does not configure the Python process.

    python scanner.py --watch --rvol 1.5

Omit --watch for a single pass. To reduce latency, restrict to eligible tickers with --symbols TCS BSE. Each pass requests five-minute history sequentially, one request per symbol. Scans may exceed five minutes on a large universe. The scanner drops expired results and reports an unfinished pass. Run disjoint subsets on successive passes if necessary. Check data coverage and broker intraday eligibility including short-sale restrictions before interpreting signals.

For replay use CSV columns symbol,date,high,low,close,volume with ISO candle start timestamps (naive means IST), share volume per candle, the ten baseline sessions and the replay session. Use a point-in-time universe and sessions file.

    python scanner.py --replay bars.csv 2026-12-21T09:35

## Rules

Use the first five-minute close outside the 09:15–09:30 opening range. No later retry if the first break fails confirmation. Require cumulative volume at least 1.5 times the mean cumulative volume at that same time over ten previous sessions. Longs close above estimated VWAP and shorts below. Estimate VWAP by weighting each completed candle's mean of high, low and close by volume. Missing or duplicate bars suppress signals.

Use the breakout close as a reference, the opposite range boundary as a paper stop and twice that risk as the target distance. First signal 09:35 IST. Stop entries at 15:00 and plan to exit by 15:15. No order placement, position tracking or automatic exits. Thresholds are research defaults without performance validation.
