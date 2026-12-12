import importlib.util
import json
from audit_final10 import ROOT,detailed
from arena import Arena

OUT=ROOT/'final13-results'
RAW=ROOT/'build/platform11'

def collect():
    replay=ROOT.parent/'replays'
    spec=importlib.util.spec_from_file_location('decoder',replay/'merge_decode.py')
    decoder=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    alphabet=decoder.build_dec_map()
    RAW.mkdir(parents=True,exist_ok=True)
    for folder in sorted(replay.glob('20261212-*/run-*.1')):
        if folder.parent.name[:15]<'20261212-155255':
            continue
        parts=sorted(folder.glob('[0-9][0-9][0-9].json'))
        if not parts:
            continue
        payload=''.join(p.read_text(encoding='utf-8-sig') for p in parts)
        path=RAW/(folder.name+'.json')
        path.write_bytes(decoder.decode_from_zh(payload,alphabet))
        yield folder.parent.name,path

def audit(p):
    r=detailed(p)
    d=json.loads(p.read_bytes());m=d['map'];s=r['seat']
    a=Arena(m['terrain'],m['calib'],m['boost_zones'],0)
    a.sequence=[f['finals']['core']['zone_idx'] for f in d['frames'] if f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
    windows=[];last=[]
    for f in d['frames']:
        a.prepare()
        last.append(a.contour.count(1-s))
        before=[a.owner.count(i) for i in (s,1-s)]
        a.step(f['cmds'])
        if a.turn==400:r['land400']=[a.score[i]-a.bonus[i] for i in (s,1-s)]
        if a.turn==600:r['land600']=[a.score[i]-a.bonus[i] for i in (s,1-s)]
        if any(e['t']=='close' and e['s']==1-s for e in f['events']):
            lost=before[0]-a.owner.count(s)
            if lost>=25:windows.append([a.turn,lost,max(last[-5:]),last[-1]])
    r['land_losses']=windows
    return r
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with (OUT/'audit.jsonl').open('w') as out:
        for folder,p in collect():
            r=audit(p);r['folder']=folder
            print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
            print(r['run'],r['opponent'],r['margin'],flush=True)
