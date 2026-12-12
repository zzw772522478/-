from collections import Counter, defaultdict
from run_final9 import BASE, DEV, TEST, OUT, json

def read(path):
    return list(map(json.loads,path.read_text().splitlines()))

def summarize(path):
    bot,opp=path.stem.split('__')
    rows=read(path)
    counts=Counter()
    margins=defaultdict(list)
    seats=set()
    for r in rows:
        assert set(r['names'])=={bot,opp}
        i=r['names'].index(bot)
        assert (r['seed'],i) not in seats
        seats.add((r['seed'],i))
        a,b=[(r['score'][j],r['lead'][j]) for j in (i,1-i)]
        counts['win' if a>b else 'loss' if a<b else 'tie']+=1
        counts['timed_win']+=r['winner']==bot
        counts['net']+=a[0]-b[0]
        margins[r['seed']].append(a[0]-b[0])
        counts['peak']=max(counts['peak'],max(r['peak_us']))
        counts['errors']+=sum(r['errors'])
        counts['short']+=r['settled']!=600
        for field in ['pickups','core_bonus','bounty','holder_turns','steals']:
            counts[field]+=r[field][i]
            counts['opp_'+field]+=r[field][1-i]
    for v in margins.values():
        if len(v)==2:
            counts['positive_maps' if sum(v)>0 else 'negative_maps' if sum(v)<0 else 'level_maps']+=1
    if rows:
        print(path.stem,len(rows),*(counts[k] for k in 'win tie loss net pickups opp_pickups errors positive_maps negative_maps'.split()))
    return dict(bot=bot,opponent=opp,**counts,complete=seats=={(seed,i) for seed in (DEV if path.parent.name=='dev' else TEST) for i in [0,1]},margins=margins)

def branches():
    grouped=defaultdict(dict)
    for row in read(OUT/'branches.jsonl'):
        grouped[row['run']][row['bot']]=row
    results=defaultdict(Counter)
    for run,bots in grouped.items():
        base=bots[BASE]
        i=base['seat']
        def margin(row):
            return row['score'][i]-row['score'][1-i]
        line=[]
        for name,row in bots.items():
            event=next((e for e in row['events'] if e['type']=='core_pickup'),None)
            side='us' if event and event['seat']==i else 'them' if event else 'none'
            diff=margin(row)-margin(base)
            change=next((row['start']+k for k,(x,y) in enumerate(zip(base['branch'],row['branch'])) if x!=y),0)
            line.append(f'{side}/{diff}/{change}')
            results[name][side]+=1
            results[name]['net_change']+=diff
            results[name]['changed']+=bool(change)
        print(run,*line)
    print(dict(results))
    return results

def compare(path, baseline, challenger):
    pairs=defaultdict(dict)
    for row in read(OUT/path):
        pairs[row['run']][row['bot']]=row
    stats=Counter()
    for run,group in pairs.items():
        if baseline not in group or challenger not in group:
            continue
        a,b=group[baseline],group[challenger]
        i=a['seat']
        assert (i,a['start'],a['end'])==(b['seat'],b['start'],b['end'])
        stats['cases']+=1
        for key,r in [('old',a),('new',b)]:
            pick=next((e for e in r['events'] if e['type']=='core_pickup'),None)
            stats[key+'_ours']+=bool(pick and pick['seat']==i)
            stats[key+'_theirs']+=bool(pick and pick['seat']!=i)
        stats['different']+=a['branch']!=b['branch']
        stats['before_forecast']+=a['branch'][:20]!=b['branch'][:20]
        delta=(b['score'][i]-b['score'][1-i])-(a['score'][i]-a['score'][1-i])
        stats['net']+=delta
        stats['better' if delta>0 else 'worse' if delta<0 else 'same']+=1
    return stats

def pair_summary():
    result={}
    for file in ('branches.jsonl','long.jsonl','second.jsonl'):
        result[file]={}
        for old,new in [(BASE,'f9_0'),('f9_0','f9_1'),('f9_0','f9_2'),('f9_1','f9_3')]:
            stats=compare(file,old,new)
            if stats:result[file][old+'__'+new]=stats
    return result


if __name__=='__main__':
    data=dict(branches=branches(),comparisons=pair_summary())
    for stage in ['dev','test']:
        data[stage]=[summarize(p) for p in sorted((OUT/stage).glob('*.jsonl'))]
    if data['test'] and all(row['complete'] for stage in ['dev','test'] for row in data[stage]):
        (OUT/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
