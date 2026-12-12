"""Same-step closure/cut opportunities against recorded replies, both seats."""
import copy,json
from report_final10 import read,OUT,REPLAYS
from arena import Arena,OPPOSITE,NEXT

def audit(r):
    data=json.loads((REPLAYS/(r['run']+'.1.json')).read_bytes())
    m=data['map']
    a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence=[f['finals']['core']['zone_idx'] for f in data['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
    for f in data['frames']:
        a.prepare()
        for e in f['events']:
            if e['t']!='close' or min(a.pos)<0:continue
            v=e['s'];s=1-v
            for d in 'UDLR':
                if d==OPPOSITE[a.direction[s]]:continue
                k=a.pos[s]
                for part in range(1,2+int(a.holder==s or k in a.boost)):
                    k=NEXT[k].get(d,-1)
                    if k<0:break
                    if a.contour[k]!=v and part==1:continue
                    b=copy.deepcopy(a)
                    cmd=f['cmds'].copy();cmd[s]=d
                    b.step(cmd)
                    if b.death[v]=='cut' and not b.death[s]:
                        yield dict(run=r['run'],turn=a.turn,attacker=data['players'][s],part=part,
                            official=f['cmds'][s],alternative=d,score=f['score'],branch=b.score)
                    break
        a.step(f['cmds'])
        assert f['score']==a.score and a.core==f['finals']['core']
if __name__=='__main__':
    total=0
    counts={}
    with (OUT/'same-turn.jsonl').open('w') as out:
        for r in read('audit'):
            total+=1
            for row in audit(r):
                counts[row['attacker']]=counts.get(row['attacker'],0)+1
                print(json.dumps(row),file=out)
    (OUT/'opportunities72.json').write_text(json.dumps(dict(matches=total,options=counts)))
