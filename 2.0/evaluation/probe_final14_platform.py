"""Enumerate short holding alternatives to actual picked-core deaths."""
import json,copy
from audit_final14_platform import OUT,RAW,simulate
from report_final14_platform import load
from arena import OPPOSITE
def route(board,d,s,end):
    def seek(b,path):
        if b.turn==end and not b.prepared:
            return path if b.holder==s else None
        if not b.prepared:b.prepare()
        for move in 'UDLR':
            if move==OPPOSITE[b.direction[s]]:continue
            c=copy.deepcopy(b);cmds=d['frames'][c.turn-1]['cmds'].copy();cmds[s]=move;c.step(cmds)
            if c.pos[s]<0 or (board.holder==s and c.holder!=s):continue
            alt=seek(c,path+move)
            if alt:return alt
    return seek(copy.deepcopy(board),'')
def probe(r):
    d=json.loads((RAW/(r['run']+'.1.json')).read_bytes());a=simulate(d);s=r['seat']
    targets={e['turn']:e for e in r['deaths'] if e['held']}
    options={}
    for f in d['frames']:
        a.prepare();t=a.turn
        for end in targets:
            if end-4<=t<=end:
                alt=route(a,d,s,end)
                if alt:options[end]=[t,alt]
        a.step(f['cmds'])
    return dict(run=r['run'],options=options,targets=list(targets))
if __name__=='__main__':
    with (OUT/'probe.jsonl').open('w') as f:
        for r in load():
            row=probe(r)
            print(json.dumps(row),file=f,flush=True)
    a=list(map(json.loads,(OUT/'probe.jsonl').read_text().splitlines()))
    print(sum(len(r['targets']) for r in a),sum(len(r['options']) for r in a))
    print([r for r in a if r['options']])
