import json
import subprocess
from run_final9 import ROOT,snapshot
from arena import index

lines=[]
for path in sorted((ROOT/'build/platform8').glob('run-*.json')):
    _,_,arena,data,_=snapshot(path,1,1)
    cases=[]
    for f in data['frames']:
        arena.prepare()
        if arena.state=='forecast' and arena.respawn_in in (20,5,1) or arena.state=='on_ground' and any(e['t']=='core_spawn' for e in f['events']):
            for seat in range(2):
                cases.append([arena.turn,arena.zone,arena.pos[seat],'UDLR'.index(arena.direction[seat]),arena.respawn_in])
        arena.step(f['cmds'])
    lines.append([arena.terrain,''.join(str(int(i in arena.boost)) for i in range(1681)),*arena.markers,len(cases)])
    lines.extend(cases)
assert lines
payload='\n'.join(' '.join(map(str,row)) for row in lines)
subprocess.run([ROOT/'build/check9.exe'],input=payload.encode(),check=True)
