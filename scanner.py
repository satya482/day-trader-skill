"""Read-only Kite Connect polling and CSV replay for NSE EQ."""
import argparse
import csv
import math
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
STEP = timedelta(minutes=5)


def local(value):
    t = datetime.fromisoformat(value) if isinstance(value, str) else value
    return t.astimezone(IST) if t.tzinfo else t.replace(tzinfo=IST)


def boundary(t):
    return t.replace(minute=t.minute // 5 * 5, second=0, microsecond=0)


def assess(rows, now, days, minimum=1.5):
    end = boundary(now)
    start = end.replace(hour=9, minute=15)
    if now.weekday() >= 5 or end.hour >= 15 or end < start:
        return "CLOSED"
    n = (end - start) // STEP
    if n < 4:
        return "WAIT"
    if len(set(days)) != 10 or len(days) != 10 or max(days) >= end.date():
        return "BAD_BASELINE"
    grid = {}
    for row in rows:
        t = local(row["date"])
        if t.date() not in days and t.date() != end.date():
            continue
        if not start.time() <= t.time() < end.time():
            continue
        h, l, c, v = (float(row[k]) for k in ("high", "low", "close", "volume"))
        if (t in grid or t != boundary(t) or not 0 < l <= c <= h
                or not math.isfinite(h) or not math.isfinite(v) or v < 0):
            return "INVALID_BAR"
        grid[t] = (h, l, c, v)
    try:
        bars = [grid[start + i * STEP] for i in range(n)]
        totals = [sum(grid[datetime.combine(d, start.time(), IST) + i * STEP][3]
                      for i in range(n)) for d in days]
    except KeyError:
        return "MISSING_BAR"
    volume = sum(b[3] for b in bars)
    if min(totals) <= 0 or not volume or not bars[-1][3]:
        return "NO_VOLUME"
    rv = volume * 10 / sum(totals)
    vwap = sum((h+l+c)*v for h,l,c,v in bars) / (3*volume)
    high = max(b[0] for b in bars[:3])
    low = min(b[1] for b in bars[:3])
    close = bars[-1][2]
    if any(not low <= b[2] <= high for b in bars[3:-1]):
        return "PRIOR_BREAK"
    if low <= close <= high:
        return "INSIDE"
    long = close > high
    if rv < minimum or (close <= vwap if long else close >= vwap):
        return "FILTERED"
    stop = low if long else high
    target = 3*close - 2*stop
    if target <= 0:
        return "INVALID_TARGET"
    side = "LONG" if long else "SHORT"
    return (f"{side}_PAPER {end:%H:%M} IST reference={close:.2f} stop={stop:.2f} "
            f"target={target:.2f} RVOL={rv:.2f} VWAP={vwap:.2f} exit_by=15:15")


def live(client, tokens, symbols, days, now, minimum):
    for symbol in symbols:
        if boundary(datetime.now(IST)) != boundary(now):
            print("Scan expired. Remaining symbols unscanned.", flush=True)
            break
        if symbol not in tokens:
            print(symbol, "NO_TOKEN")
            continue
        try:
            rows = client.historical_data(tokens[symbol], min(days).isoformat()+" 09:15:00",
                                          boundary(now).strftime("%Y-%m-%d %H:%M:%S"), "5minute")
        except Exception as exc:
            print(symbol, "KITE_ERROR", type(exc).__name__, flush=True)
            if getattr(exc, "code", None) in (401, 403, 429):
                raise SystemExit("Check Kite access or request rate") from None
        else:
            if boundary(datetime.now(IST)) != boundary(now):
                print("Scan expired during request", symbol)
                break
            print(symbol, assess(rows, now, days, minimum), flush=True)
        time.sleep(.36)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--replay", nargs=2, metavar=("CSV", "IST_TIME"))
    p.add_argument("--symbols", nargs="+")
    p.add_argument("--rvol", type=float, default=1.5)
    p.add_argument("--watch", action="store_true")
    a = p.parse_args()
    if not math.isfinite(a.rvol) or a.rvol <= 0 or (a.watch and a.replay):
        p.error("Invalid threshold or replay/watch combination")
    days = [date.fromisoformat(s) for s in Path("data/sessions.txt").read_text().splitlines()]
    with open("universe.csv") as f:
        eligible = [r["symbol"] for r in csv.DictReader(f)
                    if r["series"] == "EQ" and r["date"] == max(days).isoformat()]
    symbols = a.symbols or eligible
    if not symbols or set(symbols)-set(eligible):
        p.error("Require matching EQ universe and sessions")
    if a.replay:
        path, stamp = a.replay
        grouped = {s: [] for s in symbols}
        with open(path) as f:
            for row in csv.DictReader(f):
                if row["symbol"] in grouped:
                    grouped[row["symbol"]].append(row)
        for symbol, rows in grouped.items():
            print("REPLAY", symbol, assess(rows, local(stamp), days, a.rvol))
        return
    from kiteconnect import KiteConnect
    client = KiteConnect(api_key=os.environ["KITE_API_KEY"],
                         access_token=os.environ["KITE_ACCESS_TOKEN"], timeout=8)
    tokens = {r["tradingsymbol"]: r["instrument_token"] for r in client.instruments("NSE")
              if r["instrument_type"] == "EQ" and r["segment"] == "NSE"}
    last = None
    while True:
        now = datetime.now(IST)
        if now.weekday() >= 5 or now.hour >= 15 or not 1 <= (now.date()-max(days)).days <= 5:
            raise SystemExit("Closed or invalid universe date")
        if (now.hour, now.minute) >= (9,35) and last != boundary(now):
            last = boundary(now)
            print("Snapshot", last, flush=True)
            live(client, tokens, symbols, days, now, a.rvol)
        if not a.watch:
            break
        time.sleep(1)


if __name__ == "__main__":
    main()
