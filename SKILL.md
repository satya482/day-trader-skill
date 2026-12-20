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
5. For intraday review, obtain regular-session five-minute NSE candles from Kite or a CSV export. Save bars.csv with header symbol,start,high,low,close and ISO start timestamps in IST. Run python intraday.py bars.csv on each five-minute close. Append a local timestamp such as 2026-12-21T09:35 for replay. Verify universe.csv is from the immediately preceding session. Never reuse a stale snapshot.
6. Report only the first completed close above the 09:15–09:30 range high when fresh. Earliest trigger 09:35. No entries from 15:00 IST. Use range low as a paper stop reference and end paper exposure by 15:15 IST. Report missing data separately. No short, overnight, derivatives or order submission. No position monitoring or automatic exits. No claim of profitability.

Run python -m unittest test_nse for offline checks. Upstream MIT license applies.
