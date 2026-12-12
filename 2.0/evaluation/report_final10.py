from audit_final10 import OUT,REPLAYS,snapshot
from collections import Counter
import json
def read(name):
    return list(map(json.loads,(OUT/(name+'.jsonl')).read_text().splitlines()))
def diff(pair):return pair[0]-pair[1]
def replay(r,inputs):
    import copy
    _,_,a,data,s=inputs
    a=copy.deepcopy(a)
    deaths=held=0
    start=a.score[s]-a.score[1-s]
    for t,d in enumerate(r['branch'],r['start']):
        a.prepare()
        cmd=data['frames'][t-1]['cmds'].copy()
        cmd[s]=d
        a.step(cmd)
        deaths+=bool(a.death[s])
        held+=a.holder==s
    assert a.score==r['score']
    return dict(deaths=deaths,held=held,net=a.score[s]-a.score[1-s]-start,
        pickups=sum(e['type']=='core_pickup' and e['seat']==s for e in r['events']),
        lost=sum(e['type']=='core_steal' and e['seat']!=s for e in r['events']))
def branches(name):
    sums={};prev=None;out=[]
    for r in read(name):
        key=(r['run'],r['start'])
        if key!=prev:inputs=snapshot(REPLAYS/f"run-{key[0]}.1.json",key[1],r['end'])
        prev=key
        info=replay(r,inputs)
        opponent=inputs[3]['players'][1-r['seat']]
        for group in ['all',opponent]:
            sums.setdefault((group,r['bot']),Counter()).update(info)
        out.append(dict(run=r['run'],start=key[1],bot=r['bot'],opponent=opponent,**info))
    for k,v in sums.items():
        if k[0]=='all' or name=='external':print(*k,dict(v))
    (OUT/(name+'-metrics.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in out))

def official():
    allrows=read('audit')
    losses=[r for r in allrows if not r['win']]
    for rows in [losses,[r for r in losses if r['opponent']!='team100'],[r for r in allrows if r['win']]]:
        print(len(rows),sum(r['land'] for r in rows),sum(diff(r['bonus_core']) for r in rows),sum(r['bonus'] for r in rows))
        for side in ['ours','theirs']:
            print(sum((Counter(r[side]) for r in rows),Counter()))
        print('swings',sum(bool(r['swings']) for r in rows),sum(len(r['swings']) for r in rows),'lead550',sum(r['lead_550']>0 for r in rows))
        for wait in ['20','5']:
            print(wait,Counter(('far' if diff([v[0] for v in x[wait]])>0 else 'near/tie',x['ours']) for r in rows for x in r['races'] if 'ours' in x and wait in x and max(v[0] for v in x[wait])<99))
    with (OUT/'losses.md').open('w',encoding='utf8') as f:
        print('# team010 败局逐场分解\n\n各分差均为我方减对方。死亡后括号为该拍面对所有合法应手都能活的方向，横线表示没有。大幅掉分列记录单拍净损失至少 350 分的回合及损失量。\n\n局号|对手|座位|终差|土地|核加分|赏金|拾核我/敌|死亡回合（安全方向）|大幅掉分|550 拍前分差\n---|---|---|---|---|---|---|---|---|---|---',file=f)
        for r in losses:
            ds=[]
            for e in r['deaths']:
                safe=''.join(d for d,opts in e['moves'].items() if all(not v[0] for v in opts.values()))
                ds.append(str(e['t'])+'('+(safe or '-')+')')
            b=diff(r['bonus_core'])
            print(r['run'][4:],r['opponent'],r['seat'],r['margin'],r['land'],b,r['bonus']-b,
                '/'.join(str(r[k].get('core_pickup',0)) for k in ['ours','theirs']),','.join(ds),
                ','.join(str(e['turn'])+'(-'+str(e['before']-e['after'])+')' for e in r['swings']),r['lead_550'],sep='|',file=f)

def games(name):
    groups={}
    for r in read(name):
        a,b=sorted(r['names'])
        s=r['names'].index(a)
        vals={k:r[k][s]-r[k][1-s] for k in ['score','pickups','steals','bounty','holder_turns','core_bonus']}
        groups.setdefault((a,b),Counter()).update(n=1,w=int(r['winner']==a),errors=sum(r['errors']),**vals)
    for k,v in groups.items():print(*k,dict(v))
if __name__=='__main__':
    official()
    for name in ('dev','test','fresh','order72'):games(name)
    for name in ('key','narrow','external','key72','external72'):
        if (OUT/(name+'.jsonl')).exists():branches(name)
