#include "strategy.hpp"
#include <iostream>
#include <memory>
int main(){
    std::ios::sync_with_stdio(false);
    bot_sdk::InitState init{};
    auto& m=init.map;
    m.stage_name="prelim";
    std::cin>>init.seat>>init.max_turns>>m.map_id;
    m.tiles.resize(41);
    for(auto& row:m.tiles) std::cin>>row;
    for(auto& p:m.spawn) std::cin>>p.x>>p.y;
    m.zones.resize(3);
    for(auto& z:m.zones){
        int n; std::cin>>z.marker.x>>z.marker.y>>n;
        z.cells.resize(n);
        for(auto& p:z.cells){std::cin>>p.x>>p.y;m.boosted[p.y*41+p.x]=true;}
    }
    auto bot=std::make_unique<Strategy>(init);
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
        std::cout<<t.turn<<" "<<bot->act(t)<<std::endl;
    }
}
