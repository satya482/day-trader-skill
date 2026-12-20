import datetime as dt
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
import sys

root = Path('data')
root.mkdir(exist_ok=True)
day = dt.date.fromisoformat(sys.argv[1])
needed = int(sys.argv[2])
for i in range(needed*3):
    d = day - dt.timedelta(days=i)
    if d.weekday() >= 5:
        continue
    path = root / f'{d}.csv'
    if not path.exists():
        try:
            raw = urlopen(f'https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv',timeout=20).read()
        except HTTPError as e:
            if e.code == 404:
                print('Check holiday', d)
                continue
            raise
        if not raw.startswith(b'SYMBOL') or len(raw.splitlines()) < 1000:
            raise ValueError(d)
        path.write_bytes(raw)
    if path.read_text().splitlines()[1].split(",")[2].strip() != d.strftime("%d-%b-%Y"):
        print("Skipped mismatched session", d)
        continue
    needed -= 1
    if not needed:
        break
if needed:
    raise ValueError('Incomplete history')
