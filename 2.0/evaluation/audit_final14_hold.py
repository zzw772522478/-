"""Check access to live holder contours against actual simultaneous replies."""
import copy,json
from collections import Counter
from audit_final13_platform import OUT,simulate
from audit_final13 import RAW
from arena import NEXT,OPPOSITE

def assess(r):
    d=json.loads((RAW/(r['run']+'.1.json')).read_bytes())
    a=simulate(d);s=r['seat'];stats=[Counter(),Counter()]
    opportunities=[]
    for f in d['frames']:
        a.prepare()
        if a.holder>=0:
            h=a.holder;o=1-h; counters=stats[int(h!=s)]
            counters.update(turns=1,trail=bool(h in a.contour),
                close=sum(e['t']=='close' and e['s']==h for e in f['events']))
            h_cmd=f['cmds'][h]
            if h_cmd==OPPOSITE[a.direction[h]]:h_cmd=a.direction[h]
            new_tip=NEXT[a.pos[h]].get(h_cmd,-1)
            if new_tip>=0 and a.owner[new_tip]==h:new_tip=-1
            if a.pos[o]>=0:
                turns=1+int(a.pos[o] in a.boost)
                viable=[]
                can_reach=False
                for m in NEXT[a.pos[o]]:
                    if m==OPPOSITE[a.direction[o]]:continue
                    p=a.pos[o];touch=False
                    for part in range(turns):
                        p=NEXT[p].get(m,-1)
                        if p<0 or p in a.walls:break
                        touch |= a.contour[p]==h or (part==1 and p==new_tip)
                    if not touch:continue
                    can_reach=True
                    b=copy.deepcopy(a);cmd=f['cmds'].copy();cmd[o]=m
                    b.step(cmd)
                    if b.death[h]=='cut' and b.pos[o]>=0:viable.append(m)
                counters.update(reach=can_reach,viable=bool(viable))
                if viable:
                    opportunities.append(dict(turn=a.turn,holder=h,attacker=o,candidates=viable,played=f['cmds'][o]))
        a.step(f['cmds'])
        assert a.score==f['score'] and a.core==f['finals']['core']
    return dict(run=r['run'],seat=s,us=stats[0],opponent=stats[1],opportunities=opportunities)

if __name__=='__main__':
    out=OUT.parent/'final14-results'/'holder-audit.jsonl'
    with out.open('w',encoding='utf8') as f:
        for r in map(json.loads,(OUT/'audit.jsonl').read_text(encoding='utf8').splitlines()):
            print(json.dumps(assess(r)),file=f,flush=True)
    a=list(map(json.loads,out.read_text().splitlines()))
    print([sum((Counter(r[k]) for r in a),Counter()) for k in ('us','opponent')])
    print([(r['run'],e) for r in a for e in r['opportunities']])
