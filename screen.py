import csv
import datetime as dt
import sys
from decimal import Decimal as D
from pathlib import Path

def metrics(rows, n):
    if len(rows)<max(n,10) or n<1:
        raise ValueError('Need complete history')
    adr=sum((D(r['HIGH_PRICE'])-D(r['LOW_PRICE']))*100/D(r['LOW_PRICE']) for r in rows[:n])/n
    turnover=sum(D(r['TURNOVER_LACS']) for r in rows[:10])/1000
    return D(rows[0]['CLOSE_PRICE']),adr,turnover

def passes(price,cap,adr,turnover):
    return price>30 and cap>1000 and adr>=D('2.7') and turnover>=10

def run(n):
    root=Path('data')
    with open(root/'caps.csv') as f:
        caps=list(csv.DictReader(f))
    day=caps[0]['date']
    if any(r['date']!=day for r in caps):
        raise ValueError('Mixed cap dates')
    sessions=[]
    for path in sorted(root.glob('????-??-??.csv'),reverse=True):
        if path.stem>day:
            continue
        date=dt.date.fromisoformat(path.stem).strftime('%d-%b-%Y')
        with path.open() as f:
            rows={r['SYMBOL']:r for r in csv.DictReader(f,skipinitialspace=True)
                  if r['DATE1']==date and r['SERIES'] in ('EQ','BE','BZ','SM','ST','SZ')}
        if rows:
            sessions.append((path.stem,rows))
        if len(sessions)==max(n,10):
            break
    if len(sessions)!=max(n,10) or sessions[0][0]!=day:
        raise ValueError('Check session dates')
    (root/"sessions.txt").write_text("\n".join(d for d,_ in sessions[:10]))
    hits=[]
    skipped=[]
    for c in caps:
        s=c['symbol']
        cap=D(c['mcap_inr'])/10000000
        try:
            history=[rows[s] for _,rows in sessions]
            price,adr,t=metrics(history,n)
        except (KeyError,ArithmeticError):
            skipped.append(s)
            continue
        if passes(price,cap,adr,t):
            hits.append([day,s,history[0]['SERIES'],price,cap,round(adr,4),round(t,4)])
    with open('universe.csv','w') as f:
        writer=csv.writer(f)
        writer.writerow(['date','symbol','series','close_inr','mcap_cr',f'adr{n}_pct','turnover10_cr'])
        writer.writerows(sorted(hits,key=lambda r:-r[-1]))
    (root/'unmatched.txt').write_text('\n'.join(skipped))
    print(len(caps),'caps',len(skipped),'unmatched or incomplete',len(hits),'hits')
if __name__=='__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 20)
