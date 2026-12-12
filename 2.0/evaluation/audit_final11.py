import importlib.util,json
from audit_final10 import ROOT,detailed
OUT=ROOT/'final11-results'
RAW=ROOT/'build/platform10'
def decode():
    d=ROOT.parent/'replays'
    spec=importlib.util.spec_from_file_location('decoder',d/'merge_decode.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    alphabet=mod.build_dec_map()
    RAW.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(exist_ok=True)
    for folder in sorted(d.glob('20261212-15*/run-*.1')):
        parts=sorted(folder.glob('[0-9][0-9][0-9].json'))
        if not parts:continue
        raw=mod.decode_from_zh(''.join(p.read_text(encoding='utf-8-sig') for p in parts),alphabet)
        dest=RAW/(folder.name+'.json')
        dest.write_bytes(raw)
        yield folder.parent.name,dest
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with (OUT/'audit.jsonl').open('w') as out:
        for folder,p in decode():
            raw=json.loads(p.read_bytes())
            r=detailed(p)
            r['folder']=folder
            print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
            print(p.stem,folder,raw['players'],r['margin'],r['ours'].get('core_pickup',0),r['theirs'].get('core_pickup',0),flush=True)
