"""Audit the six final13 replays and save per-turn evidence."""
from pathlib import Path
from collections import Counter
import copy,json
from audit_final13 import collect,audit,ROOT,Arena
from probe_final10 import race
from arena import OPPOSITE
OUT=ROOT/'final13-platform-results'
OUT.mkdir(exist_ok=True)
def simulate(d):
    m=d['map']
    a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence=[c['zone_idx'] for f in d['frames'] for c in [f['finals']['core']]
                if c['state']=='forecast' and c['respawn_in']==19]
    return a
def inspect(p):
    r=audit(p);d=json.loads(p.read_bytes());s=r['seat'];o=1-s
    a=simulate(d)
    turns=[];races=[];pickup_options=[]
    for f in d['frames']:
        a.prepare();t=a.turn
        k=a.pos[s];j=a.pos[o]
        own=a.contour.count(s)
        score=a.score.copy()
        land=[a.score[i]-a.bonus[i] for i in (s,o)]
        home=k>=0 and a.owner[k]==s
        near=j>=0 and k>=0 and abs(k%41-j%41)+abs(k//41-j//41)<=4
        core=a.holder
        if a.state=='forecast' and a.respawn_in==20:
            races.append(dict(announced=t,spawn=t+20))
        if a.state=='forecast' and a.respawn_in==5:
            reaches=[race(a,i,True) if a.pos[i]>=0 else 99 for i in (s,o)]
            races[-1].update(eta=reaches,home=home,trail=own,position=k)
        for e in f['events']:
            if e['t']=='core_pickup':
                races[-1].update(turn=t,ours=e['s']==s,prep=core>=0)
                if e['s']==o:
                    options=[]
                    if k>=0 and core==-1:
                        for direction in 'UDLR':
                            if direction==OPPOSITE[a.direction[s]]:continue
                            b=copy.deepcopy(a)
                            cmds=f['cmds'].copy();cmds[s]=direction
                            b.step(cmds)
                            if b.pos[s]>=0 and b.holder!=o:options.append((direction,b.holder==s))
                    pickup_options.append(dict(t=t,prep=core>=0,options=options))
        a.step(f['cmds'])
        assert a.score==f['score'] and a.core==f['finals']['core']
        close=any(e['t']=='close' and e['s']==s for e in f['events'])
        s_land=a.score[s]-a.bonus[s]
        turns.append(dict(t=t,start=k,end=a.pos[s],heading=a.direction[s],home=home,
            own=own,aftertrail=a.contour.count(s),close=close,core=core,near=near,alive=k>=0,
            homeonly=home and a.pos[s]>=0 and a.owner[a.pos[s]]==s and own==0 and a.contour.count(s)==0,
            land=land,land_delta=s_land-land[0],margin=a.score[s]-a.score[o],
            death=a.death[s],other_death=a.death[o],time_us=f['time_us'][s]))
    r.update(pickups=pickup_options,eta=races)
    runs=[];start=None
    for x in turns+[dict(t=601,homeonly=False)]:
        if x['homeonly'] and not x['close']:
            if start is None:start=x['t']
        elif start is not None:
            end=x['t']-1
            if end-start>=5:
                seq=turns[start-1:end]
                runs.append(dict(start=start,end=end,length=len(seq),
                    near=sum(v['near'] for v in seq),distinct=len({v['start'] for v in seq}),
                    margin_delta=seq[-1]['margin']-(turns[start-2]['margin'] if start>1 else 0)))
            start=None
    r['home_runs']=runs
    r['timing_us']=[x['time_us'] for x in turns]
    r['inactive']={k:sum(v for v in vals) for k,vals in [
        ('restart',[not x['alive'] for x in turns]),
        ('homeonly',[x['homeonly'] and not x['close'] for x in turns]),
        ('home_stretch',[x['length'] for x in runs]),
        ('outside_without_close',[x['alive'] and not x['close'] and not x['homeonly'] for x in turns])]}
    r['late_delta']=[r['land600'][i]-r['land400'][i] for i in range(2)]
    (OUT/(r['run']+'-turns.jsonl')).write_text(''.join(json.dumps(x)+'\n' for x in turns),encoding='utf8')
    return r

if __name__=='__main__':
    with (OUT/'audit.jsonl').open('w',encoding='utf8') as f:
        for folder,path in collect():
            if not folder.startswith('20261212-162'):continue
            r=inspect(path);r['folder']=folder
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
            print(r['run'],r['opponent'],r['seat'],r['margin'],flush=True)
