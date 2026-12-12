import json,copy
from collections import Counter
from audit_final11 import RAW,OUT
from audit_final10 import Arena
def read(name):
    p=OUT/(name+'.jsonl')
    return list(map(json.loads,p.read_text(encoding='utf8').splitlines())) if p.exists() else []
def summarize():
    for kind in ('first','late','key','paired','holdout'):
        agg={}
        for x in read(kind):
            if kind in ('paired','holdout'):
                s=next(i for i,name in enumerate(x['names']) if name in ('yyglm_final11','f11_narrow','f11_noguard'))
                name=' vs '.join((x['names'][s],x['names'][1-s]))
                vals=dict(wins=x['winner']==x['names'][s],errors=sum(x['errors']),pickups=x['pickups'][s],
                          held=x['holder_turns'][s],margin=x['score'][s]-x['score'][1-s])
            else:
                name=x['bot'];s=x['seat']
                vals=dict(pickups=sum(e['type']=='core_pickup' and e['seat']==s for e in x['events']),
                          steals=sum(e['type']=='core_steal' and e['seat']==s for e in x['events']),
                          lost=sum(e['type']=='core_steal' and e['seat']!=s for e in x['events']),
                          margin=(x['score'][s]-x['score'][1-s])-(x['official_score'][s]-x['official_score'][1-s]))
            agg.setdefault(name,Counter()).update(n=1,**vals)
        print(kind)
        for k,v in agg.items():print(k,dict(v))
def interventions():
    agg=Counter()
    with (OUT/'interventions.jsonl').open('w') as out:
        for x in read('trace'):
            data=json.loads((RAW/f"run-{x['run']}.1.json").read_bytes());s=data['players'].index('team010')
            m=data['map'];a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
            a.sequence=[f['finals']['core']['zone_idx'] for f in data['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
            changes={e['t']:e for e in x['changes']}
            for f in data['frames']:
                a.prepare()
                if a.turn in changes:
                    e=changes[a.turn];cases=[]
                    for key in ('tactical','guard'):
                        b=copy.deepcopy(a);cmd=f['cmds'].copy();cmd[s]=e[key];b.step(cmd)
                        cases.append(dict(death=bool(b.death[s]),held=b.holder==s,
                            score=b.score[s]-b.score[1-s],enemy_dead=bool(b.death[1-s])))
                    u,v=cases
                    agg.update(n=1, prevented=u['death'] and not v['death'],
                        caused=v['death'] and not u['death'],
                        skipped_core=u['held'] and not v['held'],
                        kept_core=v['held'] and not u['held'],
                        changed_margin=v['score']-u['score'],
                        matched=e['actual']==e['guard'])
                    print(json.dumps(dict(run=x['run'],**e,outcomes=cases)),file=out)
                a.step(f['cmds'])
    print('interventions',dict(agg))
if __name__=='__main__':
    summarize()
    interventions()
