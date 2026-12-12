"""Replay every enemy pickup and test one legal team010 change at that turn."""
import copy
import json
from collections import Counter
from report_final11 import read, RAW, OUT, Arena
from arena import OPPOSITE

def opportunities(row):
    data = json.loads((RAW / (row['run']+'.1.json')).read_bytes())
    m = data['map']
    a = Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence = [c['zone_idx'] for frame in data['frames']
                  for c in [frame['finals']['core']] if c['state']=='forecast' and c['respawn_in']==19]
    s = row['seat']
    lost = {x['turn'] for x in row['races'] if x.get('ours') is False}
    for frame in data['frames']:
        a.prepare()
        if a.turn in lost:
            actions = {}
            if a.pos[s]>=0 and a.holder<0:
                for d in 'UDLR':
                    if d==OPPOSITE[a.direction[s]]:
                        continue
                    b=copy.deepcopy(a)
                    cmd=frame['cmds'].copy()
                    cmd[s]=d
                    b.step(cmd)
                    actions[d]=[b.holder,b.death[s],b.death[1-s]]
            yield dict(run=row['run'],turn=a.turn,seat=s,prepared=a.holder==1-s,
                       actual=frame['cmds'][s],actions=actions,
                       take=any(h==s and not death for h,death,_ in actions.values()),
                       deny=any(h!=1-s and not death for h,death,_ in actions.values()))
        a.step(frame['cmds'])
        assert a.score==frame['score'] and a.core==frame['finals']['core']

if __name__=='__main__':
    results=[x for row in read('audit') for x in opportunities(row)]
    print(Counter((x['prepared'],x['take'],x['deny']) for x in results))
    (OUT/'pickup.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in results))
