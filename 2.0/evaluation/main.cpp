#include "strategy.hpp"
#include <iostream>
#include <memory>
#ifdef FINAL3_EVENT_FIXTURE
// Replay harness for an SDK exposing events plus a nullable, coordinate-less core.
struct WireEvent { std::string t; int turn,s,zone_idx; };
struct ZoneCore { std::string state; int holder, hold_left, respawn_in, zone_idx; };
struct SparseTurn : bot_sdk::TurnState {
    struct { std::optional<ZoneCore> core; std::vector<WireEvent> events; } finals;
};
#endif
int main(){
    std::ios::sync_with_stdio(false);
    bot_sdk::InitState init{};
    auto& m=init.map;
    m.stage_name="prelim";
    std::cin>>init.seat>>init.max_turns>>m.map_id;
    m.tiles.resize(41);
    for(auto& row:m.tiles) std::cin>>row;
    for(auto& p:m.spawn) std::cin>>p.x>>p.y;
    int zones=3;
#ifdef FINAL15_DYNAMIC_WIRE
    if (!(std::cin>>zones) || zones<0 || zones>41*41) return 2;
#endif
    m.zones.resize(zones);
    for(auto& z:m.zones){
        int n; std::cin>>z.marker.x>>z.marker.y>>n;
        z.cells.resize(n);
        for(auto& p:z.cells){std::cin>>p.x>>p.y;m.boosted[p.y*41+p.x]=true;}
    }
    #ifdef FINAL3_AUDIT
    yyglm::CoreReader reader(init);
#else
    auto bot=std::make_unique<Strategy>(init);
#endif
    std::cout<<"ready"<<std::endl;
    bot_sdk::TurnState t{};
    t.owner.resize(41); t.contour.resize(41);
    while(std::cin>>t.turn){
        for(auto& b:t.beams) std::cin>>b.x>>b.y>>b.seat>>b.restart_in>>b.alive>>b.dir;
        for(auto* values:{&t.score,&t.lead_turns,&t.time_us,&t.finals.bonus_score})
            for(int& value:*values) std::cin>>value;
        auto& c=t.finals.core;
        std::cin>>c.state>>c.holder>>c.hold_left>>c.zone_idx>>c.respawn_in>>c.pos.x>>c.pos.y;
        for(auto* grid:{&t.owner,&t.contour}) for(auto& row:*grid) std::cin>>row;
        if(!std::cin) return 2;
#ifdef FINAL3_HIDE_EXTENSION
        t.finals.core = {};
        t.finals.core.holder = -1;
#endif
#ifdef FINAL3_AUDIT
#ifdef FINAL3_EVENT_FIXTURE
        SparseTurn sparse;
        static_cast<bot_sdk::TurnState&>(sparse)=t;
        if (c.state=="forecast") sparse.finals.core=ZoneCore{c.state,c.holder,c.hold_left,c.respawn_in,c.zone_idx};
        int n;
        if(!(std::cin>>n)) return 2;
        sparse.finals.events.resize(n);
        for(auto& e:sparse.finals.events) std::cin>>e.t>>e.turn>>e.s>>e.zone_idx;
        auto snapshot=reader.read(sparse);
        if(c.state=="forecast" && (snapshot.pos.x!=c.pos.x || snapshot.pos.y!=c.pos.y ||
                                  snapshot.respawn_in!=c.respawn_in)) return 3;
        if(c.state=="on_ground" && (snapshot.state!=c.state || snapshot.pos.x!=c.pos.x || snapshot.pos.y!=c.pos.y)) return 4;
#else
        auto snapshot=reader.read(t);
#endif
        std::cout<<t.turn<<" "<<snapshot.holder<<" "<<snapshot.hold_left;
        for (int i=0;i<2;++i) {
            const auto b=t.beams[i];
            std::cout<<" "<<(b.alive ? (snapshot.holder==i ? 2 : m.move_steps(b.x,b.y)) : 0);
        }
        std::cout<<std::endl;
#else
        std::cout<<t.turn<<" "<<bot->act(t)<<std::endl;
#endif
    }
}
