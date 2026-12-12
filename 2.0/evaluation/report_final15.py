import json,sys
from collections import Counter
from run_final15 import OUT
def report(m):
    p=OUT/(m+'.jsonl')
    if not p.exists():return
    g={}
    for r in map(json.loads,p.read_text(encoding='utf8').splitlines()):
        if 'names' in r:
            i=next(i for i,n in enumerate(r['names']) if n.startswith('f15_'))
            b=(r['names'][i],r['names'][1-i])
            c=g.setdefault(b,Counter())
            c.update(n=1,wins=r['winner']==b[0],errors=sum(r['errors']),time=r['time_us'][i],turns=r['settled'],
                **{k:r[k][i]-r[k][1-i] for k in ('score','pickups','holder_turns','steals')})
            c['peak']=max(c['peak'],r['peak_us'][i])
        else:
            b=r['bot']
            c=g.setdefault(b,Counter())
            c.update(n=1,**{k:r[k] for k in ('deaths','held','held_at_end','our_pickups','opp_pickups','margin_delta')})
            for k in ('boost_at_100','boost_at_120','pre_forecast'):
                if r[k] is not None:c.update({k:r[k][0],k+'_opp':r[k][1],k+'_n':1})
    for b,c in g.items():print(m,b,dict(c))
if __name__=='__main__':
    for m in sys.argv[1:] or ('opening','cooldown','exit','dev','holdout'):report(m)
