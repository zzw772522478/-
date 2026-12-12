"""Find a surviving cut against the recorded sequence, no new opponent policy."""
from report_final10 import read,OUT,REPLAYS,snapshot
import json,copy
from arena import OPPOSITE
def search(b,s,end,frames,path=''):
    if b.turn>=end:return
    b.prepare()
    if min(b.pos)<0:return
    for d in 'UDLR':
        if d==OPPOSITE[b.direction[s]]:continue
        c=copy.deepcopy(b)
        cmd=frames[c.turn-1]['cmds'].copy()
        cmd[s]=d
        c.step(cmd)
        if c.pos[s]<0:continue
        if c.death[1-s]=='cut':return path+d
        if c.pos[1-s]>=0:
            ans=search(c,s,end,frames,path+d)
            if ans:return ans

with (OUT/'intercept.jsonl').open('w') as f:
    for r in read('audit'):
        if r['win']:continue
        for e in r['swings']:
            t=e['turn']
            _,_,a,data,s=snapshot(REPLAYS/(r['run']+'.1.json'),t-3,t)
            example=search(a,s,t,data['frames'])
            print(json.dumps(dict(run=r['run'],turn=t,start=t-3,enemy_trail=e['enemy_trail'],
                best_immediate=max(e['choices'].values(),default=e['after'])-e['after'],cut=example)),file=f,flush=True)
