"""Decode the 13-14 batch and audit team010 crystal races."""

import asyncio
import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor

from match import ROOT, game
from run_final4 import replay_case, snapshot

REPLAYS = ROOT / "build" / "platform92"


def decode():
    replay_root = ROOT.parent / "replays"
    spec = importlib.util.spec_from_file_location("replay_decoder", replay_root / "merge_decode.py")
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    alphabet = decoder.build_dec_map()
    REPLAYS.mkdir(parents=True, exist_ok=True)
    decoded = set()
    for directory in sorted(replay_root.glob("20261212-1[34]*/run-*.1")):
        parts = sorted(directory.glob("[0-9][0-9][0-9].json"))
        if not parts or directory.name in decoded:
            continue
        raw = decoder.decode_from_zh("".join(p.read_text(encoding="utf-8-sig") for p in parts), alphabet)
        json.loads(raw)
        (REPLAYS / f"{directory.name}.json").write_bytes(raw)
        decoded.add(directory.name)
    print(f"Decoded {len(decoded)} matches")

from audit_final6 import audit,Counter
from arena import Arena
OUT=ROOT/'final10-results'
OUT.mkdir(exist_ok=True)
def review(p):
 r=audit(p);d=json.loads(p.read_bytes());m=d['map'];s=r['seat']
 a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
 a.sequence=[f['finals']['core']['zone_idx'] for f in d['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
 races=r['races']=[]
 for f in d['frames']:
  a.prepare()
  if a.state=='forecast' and a.respawn_in in (20,5):
   if a.respawn_in==20:races.append(dict(start=a.turn))
   u=a.markers[a.zone]
   races[-1][str(a.respawn_in)]=[(abs(k%41-u%41)+abs(k//41-u//41) if k>=0 else 99,a.contour.count(i)) for i in (s,1-s) for k in [a.pos[i]]]
  for e in f['events']:
   if e['t']=='core_pickup':races[-1].update(turn=a.turn,ours=e['s']==s)
  a.step(f['cmds'])
  assert a.core==f['finals']['core'] and a.score==f['score']
 return r
from arena import OPPOSITE
import copy

def detailed(p):
    r=review(p)
    s=r['seat']
    d=json.loads(p.read_bytes())
    m=d['map']
    a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence=[f['finals']['core']['zone_idx'] for f in d['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
    r['deaths']=[]
    r['spawn_closes']=[]
    r['bonus_core']=[0,0]
    last=None
    for f in d['frames']:
        a.prepare()
        t=a.turn
        for e in f['events']:
            if e['t']=='core_pickup' and e['s']==s:last=t
            if e['t']=='core_bonus':r['bonus_core'][int(e['s']!=s)]+=e['bonus']
        if any(e['t']=='down' and e['s']==s for e in f['events']):
            moves={}
            for u in 'UDLR':
                if u==OPPOSITE[a.direction[s]]:continue
                moves[u]={}
                for v in 'UDLR':
                    if v==OPPOSITE[a.direction[1-s]]:continue
                    b=copy.deepcopy(a)
                    b.step([u,v] if s==0 else [v,u])
                    moves[u][v]=[b.death[s],b.death[1-s],b.holder,b.score[s]-b.score[1-s]]
            r['deaths'].append(dict(t=t,holder=a.holder,left=a.hold_left,last=last,cmd=f['cmds'][s],reply=f['cmds'][1-s],moves=moves,trail=a.contour.count(s),events=f['events']))
        a.step(f['cmds'])
        if a.respawn_in==0 and a.state=='forecast' and a.pos[s]==a.markers[a.zone] and any(e['t']=='close' and e['s']==s for e in f['events']):
            r['spawn_closes'].append(t)
    return r

if __name__=='__main__':
    decode()
    with (OUT/'audit.jsonl').open('w') as out:
        for p in sorted(REPLAYS.glob('run*.json')):
            print(json.dumps(detailed(p)),file=out,flush=True)
