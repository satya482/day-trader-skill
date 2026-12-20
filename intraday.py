"""Paper opening range scanner. Input is one regular NSE session of five-minute bars."""
import csv
import datetime
import math
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

IST = ZoneInfo('Asia/Kolkata')
BAR_MIN = 5

# From upstream trader-scanner/scan.py (MIT).
def clock_label(t):
    """datetime or time -> '10:15 AM'."""
    h = t.hour % 12 or 12
    return "%d:%02d %s" % (h, t.minute, "AM" if t.hour < 12 else "PM")

def orb_hit(bars, n_range):
    """Stage 2, real highs and lows: the first completed bar to CLOSE above the range high."""
    rng = bars[:n_range]
    if any(b["h"] is None or b["l"] is None for b in rng):
        return None
    oh = max(b["h"] for b in rng)
    ol = min(b["l"] for b in rng)
    for k in range(n_range, len(bars)):
        b = bars[k]
        if b["c"] > oh:
            closes_at = b["start"] + datetime.timedelta(minutes=BAR_MIN)
            return {"price": round(b["c"], 2), "at": clock_label(closes_at),
                    "bar_start": b["start"].strftime("%H:%M"), "bar_index": k,
                    "or_high": round(oh, 2), "or_low": round(ol, 2),
                    "pct_over": round((b["c"] / oh - 1) * 100, 2), "_t": closes_at}
    return None


def signal(bars, now):
    start=now.replace(hour=9,minute=15,second=0,microsecond=0)
    if now.weekday()>4 or now<start or now.hour>=15:
        return 'CLOSED'
    count=int((now-start).total_seconds()//300)
    closed=sorted((b for b in bars if start<=b['start']<start+datetime.timedelta(minutes=count*5)),
                  key=lambda b:b['start'])
    if len(closed)!=count or any(b['start']!=start+datetime.timedelta(minutes=i*5)
                                for i,b in enumerate(closed)):
        return 'MISSING_OR_DUPLICATE'
    if count<4:
        return 'WAIT'
    hit=orb_hit(closed,3)
    if not hit or hit['bar_index']!=count-1:
        return 'NO_NEW_BREAKOUT'
    return f"LONG_PAPER {hit['at']} IST reference={hit['price']} stop={hit['or_low']} exit_by=15:15"

def main():
    now=datetime.datetime.now(IST)
    if len(sys.argv)>2:
        now=datetime.datetime.fromisoformat(sys.argv[2]).replace(tzinfo=IST)
        print('REPLAY',now)
    with open('universe.csv') as f:
        eligible={r['symbol'] for r in csv.DictReader(f) if r['series']=='EQ'
                  and r['date']<now.date().isoformat()}
    if not eligible:
        sys.exit('Need a prior session EQ universe')
    bars=defaultdict(list)
    with open(sys.argv[1]) as f:
        for r in csv.DictReader(f):
            if r['symbol'] not in eligible:
                continue
            ts=datetime.datetime.fromisoformat(r['start'])
            ts=ts.astimezone(IST) if ts.tzinfo else ts.replace(tzinfo=IST)
            h,l,c=[float(r[k]) for k in ('high','low','close')]
            if not 0<l<=c<=h or not math.isfinite(h):
                raise ValueError(r['symbol'])
            bars[r['symbol']].append(dict(start=ts,h=h,l=l,c=c))
    for s in sorted(eligible):
        print(s,signal(bars[s],now))

if __name__=='__main__':
    main()
