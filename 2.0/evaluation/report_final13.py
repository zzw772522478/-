from collections import Counter
from run_final13 import read

def report():
    for mode in ('land','core','late','dev','holdout','confirmation'):
        grouped={}
        for r in read(mode):
            if 'names' in r:
                i=next(i for i,n in enumerate(r['names']) if n.startswith('f13_'))
                key=(r['names'][i],r['names'][1-i])
                stat={'wins':r['winner']==key[0],'errors':sum(r['errors']),
                      'us':r['time_us'][i],'opponent_us':r['time_us'][1-i],
                      'peak':r['peak_us'][i],'turns':r['settled']}
                stat.update({k:r[k][i]-r[k][1-i] for k in ['score','pickups','holder_turns','steals']})
            else:
                i=r['seat']
                key=r['bot']
                s=r['score'];b=r['official_score']
                stat={'delta':(s[i]-s[1-i])-(b[i]-b[1-i])}
                for e in r['events']:
                    if e['type'] in ('core_pickup','core_steal','core_dissipate'):
                        k=e['type']+('' if e['seat']==i else '_opp')
                        stat[k]=stat.get(k,0)+1
            group=grouped.setdefault(key,Counter())
            peak=group.get('peak',0)
            group.update(stat,n=1)
            if 'peak' in stat:group['peak']=max(peak,stat['peak'])
        for a,b in grouped.items():
            print(mode,a,dict(b))

if __name__=='__main__':report()
