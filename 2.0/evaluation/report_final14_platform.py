import json,statistics as st
from collections import Counter,defaultdict
from audit_final14_platform import OUT
def load():
    return list(map(json.loads,(OUT/'audit.jsonl').read_text(encoding='utf8').splitlines()))
def report(a):
    print('matches',len(a),Counter((r['opponent'],r['win']) for r in a))
    for key in ('score','pick','held','bonus','steal','cut','boost','close'):
        z=[sum(r[key][i] for r in a) for i in (0,1)]
        print(key,z,[round(x/len(a),1) for x in z])
    races=[q for r in a for q in r['races'] if 'ours' in q]
    for wait in ('20','10','5','1'):
        c=Counter()
        d=Counter()
        for q in races:
            if wait not in q:continue
            l,r=q[wait]['owner']
            c[('more' if l>r else 'tie' if l==r else 'less',q['ours'])]+=1
            l,r=q[wait]['dist']
            d[('dead' if max(l,r)==99 else 'more' if l<r else 'tie' if l==r else 'less',q['ours'])]+=1
        print('zone share',wait,dict(c),'distance',dict(d))
    print('eta',Counter(('unknown' if u==v==99 else 'ahead' if u<v else 'tie' if u==v else 'behind',q['ours'])
        for q in races if '5' in q for u,v in [q['5']['eta']]))
    print('prep',Counter(q['ours'] for q in races if q['prepared']))
    down=[(r['run'],e) for r in a for e in r['deaths']]
    print('down',len(down),Counter(e['cause'] for _,e in down))
    print('held down',Counter(e['cause'] for _,e in down if e['held']),
        'safe',sum(bool(e['safe']) for _,e in down),'actual_safe',sum(bool(e['actual_safe']) for _,e in down))
    print('held death examples',sorted([(e['left'],n,e['turn'],e['cause'],e['actual_safe'],e['safe'])
                                         for n,e in down if e['held']],reverse=True)[:12])
    print('big swings',sum(len(r['swings']) for r in a),'errors',sum(sum(v for k,v in r['errors'].items() if k!='ok') for r in a))
    for r in a:
        print(r['run'],r['map'],r['seat'],r['score'],r['pick'],r['held'],r['boost'],len(r['deaths']),
              [(x['spawn'],x.get('pickup'),x.get('ours'),x.get('5',{}).get('owner'),x.get('5',{}).get('eta')) for x in r['races']])
if __name__=='__main__':report(load())
