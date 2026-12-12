import asyncio,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from audit_final11 import OUT,RAW
from run_final4 import ROOT,snapshot,replay_case
from match import game
BASE='yyglm_final9-2'
V10='yyglm_final10'
CAND='f11_narrow'
NO='f11_noguard'
def rows():
    return list(map(json.loads,(OUT/'audit.jsonl').read_text(encoding='utf8').splitlines()))

def replay(mode):
    def cases():
        for r in rows():
            n=int(r['run'][4:])
            windows=[(100,145)] if mode=='first' else [(x['start']+15,x['start']+32) for x in r['races'][1:] if 'ours' in x]
            if mode=='late':windows=windows[:2]
            if mode=='key':
                windows={43890:[(451,459),(575,584)],43804:[(125,137)],43889:[(121,132)],
                         43803:[(111,121)],43810:[(311,332)]}.get(n,[])
            for t,end in windows:
                p=RAW/f'run-{n}.1.json'
                inp=snapshot(p,t,end)
                for bot in (BASE,V10,NO,CAND):yield (n,t,end,bot,inp)
    with ThreadPoolExecutor(4) as pool, (OUT/(mode+'.jsonl')).open('w') as f:
        for r in pool.map(replay_case,cases()):print(json.dumps(r),file=f,flush=True)

def trace():
    def task(r):
        n=int(r['run'][4:])
        init,prefix,_,data,s=snapshot(RAW/f'run-{n}.1.json',1,600)
        with subprocess.Popen([str(ROOT/'build/f11_trace10.exe')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as p:
            output,error=p.communicate(init+b''.join(x[1] for x in prefix))
            assert p.returncode==0
        trace=[line.split() for line in error.decode().splitlines()]
        assert all(len(log)==5 for log in trace)
        changes=[dict(t=int(t),planned=a,resource=b,tactical=c,guard=d,actual=data['frames'][int(t)-1]['cmds'][s])
                 for t,a,b,c,d in trace if c!=d]
        agreement=sum(line.split()[-1]==x[2].encode() for line,x in zip(output.splitlines()[1:],prefix))
        return dict(run=n,changes=changes,agreement=agreement)
    with ThreadPoolExecutor(4) as pool,(OUT/'trace.jsonl').open('w') as f:
        for x in pool.map(task,rows()):print(json.dumps(x),file=f,flush=True)

async def paired(holdout=False):
    seeds=(122939,216091,343901,478907,741397,903311) if holdout else (283633,423679,657557)
    gate=asyncio.Semaphore(5)
    async def pair(a,b,i,k):
        async with gate:
            for names in ([a,b],[b,a]):
                r=await game(names,k,i%3)
                print(json.dumps(r),file=f,flush=True)
    with (OUT/('holdout.jsonl' if holdout else 'paired.jsonl')).open('w') as f:
        await asyncio.gather(*(pair(a,b,i,k) for a,b in ([(NO,V10),(NO,BASE)] if holdout else [(CAND,V10),(CAND,BASE),(NO,BASE)])
                               for i,k in enumerate(seeds)))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='trace':trace()
    elif mode in ('paired','holdout'):asyncio.run(paired(mode=='holdout'))
    else:replay(mode)
