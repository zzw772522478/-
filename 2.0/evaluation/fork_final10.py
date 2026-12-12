from audit_final10 import *
def search(n,t,end):
    init,prefix,a,data,s=snapshot(REPLAYS/f'run-{n}.1.json',t,end)
    frames=data['frames']
    result={}
    def walk(b,path):
        if b.turn==end:
            kind='held' if b.holder==s else 'other'
            result.setdefault(kind+path[0],path)
            return
        b.prepare()
        for d in 'UDLR':
            if d==OPPOSITE[b.direction[s]]:continue
            c=copy.deepcopy(b)
            cmd=frames[c.turn-1]['cmds'].copy()
            cmd[s]=d
            c.step(cmd)
            if c.pos[s]>=0:walk(c,path+d)
    walk(copy.deepcopy(a),'')
    print(n,t,end,s,result)
    for f in frames[t-1:end]:
        a.prepare()
        print(a.turn,a.pos,a.direction,f['cmds'],a.holder,a.contour.count(s),a.score)
        a.step(f['cmds'])
if __name__=='__main__':
    for n,t,end in [(43583,408,411),(43553,526,529),(43526,510,513),(43583,406,411)]:
        search(n,t,end)
