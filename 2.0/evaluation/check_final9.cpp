// Compare the reverse lookup to forward enumeration on public replay states.
#include "../yyglm_final9/crystal.hpp"
#include <iostream>
#include <cassert>
#include <string>

struct Edge { int first=-1,last=-1; };
Edge edges[1681][4];

int enumerate(int start,int dir,int wait,int target) {
    std::vector<int> current{4*start+dir}, next;
    std::array<int,crystal::states> seen{};
    int best=crystal::never;
    for(int t=1;!current.empty() && 2*t-1<best;++t) {
        next.clear();
        for(int key:current) for(int d=0;d<4;++d) {
            if(d==((key%4)^1)) continue;
            Edge edge=edges[key/4][d];
            if(edge.last<0) continue;
            if(t==wait && edge.last==target) return 2*t;
            if(t>wait && (edge.first==target || edge.last==target))
                best=std::min(best,2*t-int(edge.first==target));
            int dest=4*edge.last+d;
            if(t<=wait ? seen[dest]==t : seen[dest]>wait) continue;
            seen[dest]=t;
            next.push_back(dest);
        }
        current.swap(next);
    }
    return best;
}

int main(){
    std::string terrain,boost;
    int checks=0,announcements=0;
    while(std::cin>>terrain>>boost){
        int targets[3];
        crystal::Access table[3];
        for(int& k:targets) std::cin>>k;
        auto step=[&](int k,int d){
            int y=k/41+(d==1)-(d==0),x=k%41+(d==3)-(d==2);
            return x<0 || y<0 || x>=41 || y>=41 || terrain[y*41+x]=='#' ? -1 : y*41+x;
        };
        for(int k=0;k<1681;++k) for(int d=0;d<4;++d){
            int v=step(k,d);
            edges[k][d]={v,v<0 || boost[k]=='0' ? v : step(v,d)};
        }
        for(int z=0;z<3;++z)table[z].build(edges,targets[z]);
        crystal::Rotation tracker;
        int n;
        std::cin>>n;
        while(n--){
            int turn,z,k,h,wait;
            std::cin>>turn>>z>>k>>h>>wait;
            if(wait==20 && tracker.spawn<turn+wait){
                assert(tracker.candidates()&(1<<z));
                tracker.observe(z,turn+wait);
                ++announcements;
            }
            if(k<0)continue;
            assert(table[z].eta(k,h,wait)==enumerate(k,h,wait,targets[z]));
            ++checks;
        }
    }
    std::cout<<checks<<" ETA checks, "<<announcements<<" rotations passed\n";
}
