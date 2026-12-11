#pragma once
#include <array>
#include <vector>
#include <string>
#include <utility>
namespace bot_sdk {
struct Point { int x=-1,y=-1; };
struct Zone { Point marker; std::vector<Point> cells; };
struct Map {
    int size=41;
    std::string stage_name, map_id;
    std::vector<std::string> tiles;
    std::array<Point,2> spawn;
    std::vector<Zone> zones;
    std::array<bool,1681> boosted{};
    Map()=default;
    Map(int n,std::string stage,std::string id,std::vector<std::string> t,
        std::array<Point,2> s,std::vector<Zone> z)
        :size(n),stage_name(stage),map_id(id),tiles(std::move(t)),spawn(s),zones(std::move(z)){
        for(auto& zone:zones) for(auto p:zone.cells) boosted[p.y*size+p.x]=true;
    }
    const auto& terrain()const{return tiles;}
    const auto& calib()const{return spawn;}
    const auto& boost_zones()const{return zones;}
    const auto& stage()const{return stage_name;}
    const auto& id()const{return map_id;}
    int move_steps(int x,int y)const{return boosted[y*size+x]?2:1;}
};
struct InitState { int seat,max_turns; Map map; };
struct Beam {int x,y,seat,restart_in; bool alive; char dir;};
struct Core { std::string state; int holder,hold_left,zone_idx,respawn_in; Point pos; };
struct Finals {Core core; std::array<int,2> bonus_score;};
struct TurnState {
    int turn; std::vector<std::string> owner,contour;
    std::array<Beam,2> beams;
    std::array<int,2> score,lead_turns,time_us;
    Finals finals;
};
}
