"""Check both-zone positioning on every second spawn, including won games."""
import json
from run_final9 import OUT,ROOT,snapshot,replay_case,BASE
from concurrent.futures import ThreadPoolExecutor

def cases():
    for path in sorted((ROOT/'build/platform8').glob('run-*.json')):
        data=json.loads(path.read_bytes())
        run=int(path.name[4:9])
        starts=[f['turn'] for f in data['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
        t=starts[1]
        start,end=t-20,t+40
        init,prefix,a,data,s=snapshot(path,start,end)
        if starts[0]<start-40:
            prior=snapshot(path,starts[0],starts[0])[1][-1]
            prefix.insert(0,prior)
        for name in (BASE,'f9_0','f9_1'):
            yield run,start,end,name,(init,prefix,a,data,s)

if __name__=='__main__':
    with ThreadPoolExecutor(1) as pool,(OUT/'second.jsonl').open('x') as stream:
        for row in pool.map(replay_case,cases()):
            print(json.dumps(row),file=stream,flush=True)
