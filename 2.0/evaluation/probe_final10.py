import copy,json
from audit_final10 import OUT,REPLAYS,Arena,OPPOSITE
from arena import NEXT
from collections import Counter

def race(a,s,blocked):
    target=a.markers[a.zone]
    wait=a.respawn_in
    layer={(a.pos[s],a.direction[s],False)}
    for t in range(1,7):
        following=set()
        best=99
        for k,h,closed in layer:
            for d in NEXT[k]:
                if d==OPPOSITE[h]:continue
                u=k
                home=closed
                steps=1+(k in a.boost)
                arrival=99
                for part in range(steps):
                    u=NEXT[u].get(d,-1)
                    if u<0 or u in a.walls or (blocked and not home and a.contour[u]==s):break
                    home |= a.owner[u]==s
                    if u==target and t>wait:arrival=2*t-1+part
                else:
                    if t==wait and u==target:arrival=2*t
                    best=min(best,arrival)
                    following.add((u,d,home))
        if best<99:return best
        layer=following
    return 99

def candidates(a,s,until,frames):
    # Exhaust all own directions with recorded opponent from this fork.
    def search(b,path):
        if b.turn==until and not b.prepared:return path
        if not b.prepared:b.prepare()
        for d in 'UDLR':
            if d==OPPOSITE[b.direction[s]]:continue
            c=copy.deepcopy(b)
            cmd=frames[c.turn-1]['cmds'].copy()
            cmd[s]=d
            c.step(cmd)
            if c.pos[s]<0 or (a.holder==s and c.holder!=s):continue
            result=search(c,path+d)
            if result:return result
    return search(a,'')

def probe(p,r):
    d=json.loads(p.read_bytes())
    m=d['map'];s=r['seat']
    a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence=[f['finals']['core']['zone_idx'] for f in d['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
    races=[];forks={}
    for f in d['frames']:
        a.prepare();t=a.turn
        for e in r['deaths']:
            if e['t']-4<=t<=e['t']:
                path=candidates(a,s,e['t'],d['frames'])
                if path:forks[e['t']]=[t,path,e['t']-t]
        if a.state in ('forecast','on_ground') and a.respawn_in<=5 and min(a.pos)>=0 and 1-s in a.contour:
            u=a.markers[a.zone]
            if max(abs(k%41-u%41)+abs(k//41-u//41) for k in a.pos)<=12:
                early=race(a,1-s,False)
                if early<99:
                    actual=race(a,1-s,True)
                    if actual>early:
                        ours=race(a,s,True)
                        races.append([t,early,actual,ours])
        a.step(f['cmds'])
    return dict(run=r['run'],forks=forks,races=races)

if __name__=='__main__':
    with (OUT/'probe.jsonl').open('w') as out:
        for r in map(json.loads,(OUT/'audit.jsonl').read_text().splitlines()):
            print(json.dumps(probe(REPLAYS/(r['run']+'.1.json'),r)),file=out,flush=True)
