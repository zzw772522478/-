"""Audit final14 platform matches and measure access to the announced boost zone."""
import copy,json,importlib.util
from collections import Counter
from audit_final13_platform import simulate
from audit_final13 import ROOT
from probe_final10 import race
from arena import OPPOSITE

OUT=ROOT/'final14-platform-results'
RAW=ROOT/'build/platform14'
OUT.mkdir(exist_ok=True)
RAW.mkdir(parents=True,exist_ok=True)
def inputs():
    replay=ROOT.parent/'replays'
    spec=importlib.util.spec_from_file_location('decoder',replay/'merge_decode.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    alphabet=mod.build_dec_map()
    for folder in sorted(replay.glob('20261212-*/run-*.1')):
        if folder.parent.name[:15]<'20261212-165906':continue
        parts=sorted(folder.glob('[0-9][0-9][0-9].json'))
        if not parts:continue
        payload=''.join(p.read_text(encoding='utf-8-sig') for p in parts)
        path=RAW/(folder.name+'.json')
        path.write_bytes(mod.decode_from_zh(payload,alphabet))
        yield folder.parent.name,path

def inspect(folder,p):
    d=json.loads(p.read_bytes());s=d['players'].index('team010');o=1-s
    a=simulate(d); m=d['map']; sides=[s,o]; race_rows=[]; deaths=[]; gains=[]; boosts=[0,0]
    closes=[0,0]; held=[0,0]; bonus=[0,0]; picks=[0,0]; steals=[0,0]; cuts=[0,0]; land_losses=[]
    first_zone_home=None
    for f in d['frames']:
        a.prepare();t=a.turn
        base=a.score.copy(); land=[a.score[i]-a.bonus[i] for i in sides]
        for i,k in enumerate(sides):
            boosts[i]+=a.holder!=k and a.pos[k] in a.boost
            held[i]+=a.holder==k
        if a.state=='forecast' and a.respawn_in in (20,10,5,1):
            z=a.zone
            cells=[y*41+x for x,y in m['boost_zones'][z]['cells']]
            target=a.markers[z]
            if a.respawn_in==20:race_rows.append(dict(spawn=t+20,zone=z))
            q=dict(owner=[sum(a.owner[k]==i for k in cells) for i in sides],
                zone_size=len(cells),near=[min((abs(p%41-k%41)+abs(p//41-k//41) for k in cells),default=99) if p>=0 else 99 for p in [a.pos[i] for i in sides]],
                dist=[abs(a.pos[i]%41-target%41)+abs(a.pos[i]//41-target//41) if a.pos[i]>=0 else 99 for i in sides],
                marker=a.owner[target], home=[a.pos[i]>=0 and a.owner[a.pos[i]]==i for i in sides],
                trails=[a.contour.count(i) for i in sides])
            if a.respawn_in==5:q['eta']=[race(a,i,True) if a.pos[i]>=0 else 99 for i in sides]
            race_rows[-1][str(a.respawn_in)]=q
        for e in f['events']:
            kind=e['t'];i=int(e.get('s',s)!=s)
            if kind=='core_pickup':
                picks[i]+=1
                race_rows[-1].update(pickup=t,ours=i==0,prepared=a.holder>=0)
            if kind=='core_steal':steals[i]+=1
            if kind=='core_bonus':bonus[i]+=e['bonus']
            if kind=='close':closes[i]+=1
            if kind=='cut':cuts[i]+=1
        got_down=any(e['t']=='down' and e['s']==s for e in f['events'])
        if got_down:
            options={};theirs=f['cmds'][o]
            for move in 'UDLR':
                if move==OPPOSITE[a.direction[s]]:continue
                options[move]={}
                for reply in 'UDLR':
                    if reply==OPPOSITE[a.direction[o]]:continue
                    b=copy.deepcopy(a);cmds=f['cmds'].copy();cmds[s]=move;cmds[o]=reply;b.step(cmds)
                    options[move][reply]=b.death[s]
            deaths.append(dict(turn=t,held=a.holder==s,left=a.hold_left if a.holder==s else 0,
                trail=a.contour.count(s),actual=f['cmds'][s],reply=theirs,
                safe=[m for m,v in options.items() if not any(v.values())],
                actual_safe=[m for m,v in options.items() if not v.get(theirs)]))
        a.step(f['cmds'])
        assert a.score==f['score'] and a.core==f['finals']['core']
        if got_down:deaths[-1]['cause']=a.death[s]
        if t in (100,120,400,600):gains.append([t,*[a.score[i]-a.bonus[i] for i in sides]])
        delta=(a.score[s]-a.score[o])-(base[s]-base[o])
        if delta<=-250:land_losses.append([t,delta])
    return dict(run=p.stem.split('.')[0],folder=folder,opponent=d['players'][o],seat=s,map=m['id'],
        score=[a.score[i] for i in sides],win=d['result']['winner']==s,boost=boosts,held=held,pick=picks,
        steal=steals,bonus=bonus,close=closes,cut=cuts,gains=gains,races=race_rows,deaths=deaths,swings=land_losses,
        errors=Counter(str(x['status'][s]) for x in d['observations'] if 'status' in x))
if __name__=='__main__':
    with (OUT/'audit.jsonl').open('w',encoding='utf8') as f:
        for folder,p in inputs():
            row=inspect(folder,p)
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            print(row['run'],row['opponent'],row['score'],flush=True)
