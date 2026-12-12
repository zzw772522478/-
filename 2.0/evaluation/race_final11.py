"""Compare six-turn static reach at T-5. Ignores future trails and collisions."""
from report_final11 import read,RAW as REPLAYS,OUT
from probe_final10 import race,Arena
from collections import Counter
import json
def describe():
    rows=read('reach')
    for group in [False,True]:
        r=[x for x in rows if x['win']==group]
        print(group,len(r),Counter((x['timing'],x['ours']) for x in r))
        print(Counter((x['home'],x['ours']) for x in r if x['timing'] in ('ahead','tie')))
        print(Counter((x['gate'],x['ours']) for x in r))
def run():
    with (OUT/'reach.jsonl').open('w') as out:
        for r in read('audit'):
            d=json.loads((REPLAYS/(r['run']+'.1.json')).read_bytes())
            m=d['map'];s=r['seat']
            a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
            a.sequence=[f['finals']['core']['zone_idx'] for f in d['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
            cases={x['start']+15:x['ours'] for x in r['races'] if 'ours' in x}
            for f in d['frames']:
                a.prepare()
                if a.turn in cases:
                    u=a.markers[a.zone]
                    ts=[race(a,i,True) if a.pos[i]>=0 else 99 for i in (s,1-s)]
                    home=a.pos[s]>=0 and a.owner[a.pos[s]]==s
                    gate=home and abs(a.pos[s]%41-u%41)+abs(a.pos[s]//41-u//41)<=10 and a.turn<=589
                    x,y=ts
                    timing='dead' if min(a.pos)<0 else 'unknown' if x==y==99 else 'ahead' if x<y else 'behind' if x>y else 'tie'
                    print(json.dumps(dict(run=r['run'],turn=a.turn,win=r['win'],ours=cases[a.turn],eta=ts,timing=timing,home=home,gate=gate)),file=out)
                a.step(f['cmds'])
if __name__=='__main__':
    run()
    describe()
