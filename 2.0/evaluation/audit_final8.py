"""Decode the 11:00 batch and audit team010 crystal races."""

import asyncio
import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor

from match import ROOT, game
from run_final4 import replay_case, snapshot

REPLAYS = ROOT / "build" / "final8-replays"


def decode():
    replay_root = ROOT.parent / "replays"
    spec = importlib.util.spec_from_file_location("replay_decoder", replay_root / "merge_decode.py")
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    alphabet = decoder.build_dec_map()
    REPLAYS.mkdir(parents=True, exist_ok=True)
    decoded = set()
    for directory in sorted(replay_root.glob("20261212-11*/run-*.1")):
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
OUT=ROOT/'final8-results'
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
if __name__=='__main__':
 decode()
 with (OUT/'audit.jsonl').open('w') as out:
  for p in sorted(REPLAYS.glob('run*.json')):
   r=review(p);print(json.dumps(r),file=out);print(r['run'],r['opponent'],r['margin'],r['ours'].get('core_pickup',0),r['theirs'].get('core_pickup',0))
