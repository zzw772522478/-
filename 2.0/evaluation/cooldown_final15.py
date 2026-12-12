"""Count ownership in each still-possible zone just before announcement."""
import json,copy
from collections import Counter
from run_final15 import OUT,RAW,snapshot

def run():
    p=OUT/'cooldown.jsonl'
    if not p.exists():return
    cases={}
    stats={}
    with (OUT/'cooldown-coverage.jsonl').open('w') as f:
        for r in map(json.loads,p.read_text().splitlines()):
            n=r['run'];t=r['start'];end=r['end']
            if n not in cases:cases[n]=snapshot(RAW/f'run-{n}.1.json',t,end)
            _,_,initial,d,s=cases[n]
            a=copy.deepcopy(initial)
            last=-1; used=set()
            for f0 in d['frames'][:t-1]:
                c=f0['finals']['core']
                if c['state']=='forecast' and c['respawn_in']==19:
                    if len(used)==3:used=set()
                    last=c['zone_idx'];used.add(last)
            candidates=sorted(set(range(3))-(used if len(used)<3 else {last}))
            assert len(candidates)==2
            for turn,move in enumerate(r['branch'],t):
                a.prepare()
                if a.state=='cooldown' and a.respawn_in==21:
                    coverage=[]
                    for z in candidates:
                        cells=[y*41+x for x,y in d['map']['boost_zones'][z]['cells']]
                        coverage.append([sum(a.owner[k]==i for k in cells) for i in (s,1-s)])
                    count=sum(l>r for l,r in coverage)
                    stats.setdefault(r['bot'],Counter()).update(n=1,any=int(count>0),both=int(count==2),
                        our_cells=sum(p[0] for p in coverage),opp_cells=sum(p[1] for p in coverage))
                    print(json.dumps(dict(run=n,bot=r['bot'],candidates=candidates,coverage=coverage)),file=f)
                    break
                cmd=d['frames'][turn-1]['cmds'].copy();cmd[s]=move;a.step(cmd)
    for b,m in stats.items():print(b,dict(m))
if __name__=='__main__':run()
