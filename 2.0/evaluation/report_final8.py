from audit_final8 import OUT,REPLAYS,Counter,json
def rows(p):return list(map(json.loads,p.read_text().splitlines()))
def platform():
 rs=rows(OUT/'audit.jsonl')
 for g in [rs,[r for r in rs if not r['win']]]:
  print(len(g),'land bonus',sum(r['land'] for r in g),sum(r['bonus'] for r in g))
  for side in ['ours','theirs']:
   c=sum((Counter(r[side]) for r in g),Counter())
   ev=[e for r in g for f in json.loads((REPLAYS/(r['run']+'.1.json')).read_bytes())['frames'] for e in f['events'] if e.get('s')==(r['seat'] if side=='ours' else 1-r['seat'])]
   print(side,c,'crystal',sum(e['bonus'] for e in ev if e['t']=='core_bonus'),'bounty',sum(e['total'] for e in ev if e['t']=='bounty'))
  print('swing',Counter(a['holder']==1-r['seat'] for r in g for a in r['swings']))
  print('near ours',Counter((a['20'][0][0]<=a['20'][1][0],a['ours']) for r in g for a in r['races'] if 'turn' in a))
  print('first',Counter(r['races'][0].get('ours') for r in g))
def branches():
 result=Counter()
 for r in rows(OUT/'branches.jsonl')+rows(OUT/'home.jsonl')+rows(OUT/'cash.jsonl'):
  i=r['seat'];name=r['bot']
  pick=next((e for e in r['events'] if e['type']=='core_pickup'),None)
  result[name,'net']+=r['score'][i]-r['score'][1-i]
  result[name,'me' if pick and pick['seat']==i else 'them' if pick else 'none']+=1
  print(r['run'],name,r['score'][i]-r['score'][1-i],('+' if pick['seat']==i else '-')+str(pick['turn']) if pick else '.',sum(a!=b for a,b in zip(r['official'],r['recorded'])))
 print(result)
def checked_summary():
    out=[]
    for folder in [OUT,OUT/'confirm',OUT/'cash']:
        files=sorted(folder.glob('*__*.jsonl'))
        assert len(files)==4
        reference=None
        for p in files:
            records=rows(p)
            target=p.stem.split('__')[0]
            pairs={(r['seed'],r['names'].index(target)) for r in records}
            assert len(records)==len(pairs)==12 and len({s for s,i in pairs})==6
            if reference is None:reference=pairs
            assert pairs==reference
            result=Counter()
            for r in records:
                assert r['settled']==600 and not any(r['errors']),r
                i=r['names'].index(target)
                assert set(r['names'])==set(p.stem.split('__'))
                a,b=[(r['score'][j],r['lead'][j]) for j in [i,1-i]]
                result['win' if a>b else 'loss' if a<b else 'tie']+=1
                result['margin']+=a[0]-b[0]
                result['peak']=max(result['peak'],max(r['peak_us']))
                result['with_time']+=r['winner']==target
                for k in ['pickups','holder_turns','core_bonus','bounty','steals']:
                    result[k]+=r[k][i]
                    result['opp_'+k]+=r[k][1-i]
            out.append(dict(file=p.relative_to(OUT).as_posix(),**result))
    (OUT/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    return out
if __name__=='__main__':
    platform()
    branches()
    for item in checked_summary():print(item)
