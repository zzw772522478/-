"""Inspect candidate-zone control during cooldown without using the future marker."""
import json
from collections import Counter
from audit_final14_platform import OUT,RAW,simulate
from report_final14_platform import load
def inspect(row):
    d=json.loads((RAW/(row['run']+'.1.json')).read_bytes())
    s=row['seat'];sides=(s,1-s);a=simulate(d)
    zones=[[y*41+x for x,y in z['cells']] for z in d['map']['boost_zones']]
    used=set();last=None;cool=[]
    for f in d['frames']:
        a.prepare()
        if a.state=='forecast' and a.respawn_in==20:
            if len(used)==3:used.clear()
            assert a.zone not in used and a.zone!=last
            last=a.zone;used.add(a.zone)
            if cool and 'actual' not in cool[-1]:
                assert a.zone in cool[-1]['candidates']
                cool[-1]['actual']=a.zone
        if a.state=='cooldown' and a.respawn_in in (40,21) and last is not None:
            candidates=sorted(set(range(3))-(used if len(used)<3 else {last}))
            if a.respawn_in==40:cool.append(dict(turn=a.turn,candidates=candidates))
            if not cool:continue
            snap=[]
            for z in candidates:
                cells=zones[z]
                snap.append(dict(zone=z,owner=[sum(a.owner[k]==i for k in cells) for i in sides],
                    dist=[min(abs(a.pos[i]%41-k%41)+abs(a.pos[i]//41-k//41) for k in cells) if a.pos[i]>=0 else 99 for i in sides],
                    marker=a.owner[a.markers[z]]))
            cool[-1][str(a.respawn_in)]=snap
        a.step(f['cmds'])
    for x in cool:
        if 'actual' in x:
            f=next(z for z in row['races'] if z['spawn']==x['turn']+40)
            x['ours']=f.get('ours')
    return dict(run=row['run'],seat=s,cool=cool)
if __name__=='__main__':
    a=[inspect(r) for r in load()]
    (OUT/'cooldown.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in a))
    cool=[x for r in a for x in r['cool'] if '21' in x and 'actual' in x and x['ours'] is not None]
    print('candidate count',Counter(len(x['candidates']) for x in cool))
    for size in [1,2]:
        for wait in ['40','21']:
            print(size,wait,Counter((sum(q['owner'][0]>q['owner'][1] for q in x[wait]),x['ours'])
               for x in cool if len(x['candidates'])==size and wait in x))
    print('expanded',[(r['run'],x) for r in a for x in r['cool'] if '21' in x and len(x['candidates'])==2 and sum(y['owner'][0]>y['owner'][1] for y in x['21'])==2][:4])
