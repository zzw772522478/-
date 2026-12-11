#pragma once
#include "bot_sdk.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <iterator>
#include <optional>
#include <string>
#include <tuple>
#include <vector>

namespace yyglm {
struct CoreSnapshot {
    std::string state;
    int holder = -1, hold_left = 0, respawn_in = 0;
    bot_sdk::Point pos{-1,-1};
};

template<class T> const T* present(const T& v) { return &v; }
template<class T> const T* present(const std::optional<T>& v) { return v ? &*v : nullptr; }
template<class P> auto coord(const P& p, int) -> decltype(bot_sdk::Point{p.x,p.y}) { return {p.x,p.y}; }
template<class P> auto coord(const P& p, long) -> decltype(p.size(),bot_sdk::Point{p[0],p[1]}) {
    return p.size() == 2 ? bot_sdk::Point{p[0],p[1]} : bot_sdk::Point{-1,-1};
}
inline bool on_map(bot_sdk::Point p) { return p.x>=0 && p.x<41 && p.y>=0 && p.y<41; }

// Probe members independently: a nullable or unavailable pos must not hide holder.
#define YYGLM_INTEGER(name) \
template<class T> auto field_##name(const T& v,int) -> decltype(int(*present(v.name))) { \
    auto p=present(v.name); return p ? int(*p) : -1; } \
template<class T> int field_##name(const T&,long) { return -1; }
YYGLM_INTEGER(holder)
YYGLM_INTEGER(hold_left)
YYGLM_INTEGER(respawn_in)
YYGLM_INTEGER(zone_idx)
YYGLM_INTEGER(turn)
YYGLM_INTEGER(s)
YYGLM_INTEGER(seat)
#undef YYGLM_INTEGER
template<class T> auto field_pos(const T& v,int) -> decltype(coord(*present(v.pos),0)) {
    auto p=present(v.pos); return p ? coord(*p,0) : bot_sdk::Point{-1,-1};
}
template<class T> bot_sdk::Point field_pos(const T&,long) { return {-1,-1}; }
template<class T> auto field_state(const T& v,int) -> decltype(std::string(*present(v.state))) {
    auto p=present(v.state); return p ? std::string(*p) : std::string{};
}
template<class T> std::string field_state(const T&,long) { return {}; }
struct CoreInput {
    CoreSnapshot core;
    int zone=-1;
    const char *api="no-finals", *events="unavailable";
};
template<class F> auto read_object(const F& f, CoreInput& in,int) -> decltype(present(f.core),void()) {
    const auto* c=present(f.core);
    if (!c) { in.api="empty-core"; return; }
    in.api="object";
    in.core={field_state(*c,0),field_holder(*c,0),field_hold_left(*c,0),
             field_respawn_in(*c,0),field_pos(*c,0)};
    in.zone=field_zone_idx(*c,0);
}
template<class F> void read_object(const F&,CoreInput& in,long) { in.api="no-core"; }
template<class E> auto event_kind(const E& e,int) -> decltype(std::string(e.t)) { return std::string(e.t); }
template<class E> auto event_kind(const E& e,long) -> decltype(std::string(e.type)) { return std::string(e.type); }
struct EventHistory {
    int holder=-1, until=0, next_spawn=0;
    bool ground=false;
    bot_sdk::Point pos{-1,-1};
};
template<class F,class Apply> auto read_events(const F& f,CoreInput& in,Apply apply,int)
    -> decltype(event_kind(*std::begin(*present(f.events)),0),void()) {
    auto events=present(f.events);
    in.events=events ? "available" : "empty-optional";
    if(events) for(const auto& e:*events) apply(e,event_kind(e,0));
}
template<class F,class Apply> void read_events(const F&,CoreInput&,Apply,long) {}
template<class S,class Apply> auto read_input(const S& s,Apply apply,int) -> decltype(present(s.finals),CoreInput{}) {
    CoreInput in;
    if(auto f=present(s.finals)) { read_object(*f,in,0); read_events(*f,in,apply,0); }
    else in.api="empty-finals";
    return in;
}
template<class S,class Apply> CoreInput read_input(const S&,Apply,long) { return {}; }

// On the legacy protocol, maintain possible spawn orders. Only consume past
// movements and public map data. An undisclosed random marker is unknowable.
class CoreReader {
    struct World {
        int zone=-1, mask=0, holder=-1, left=0, spawn=120;
        auto key() const { return std::tie(zone,mask,holder,left,spawn); }
    };
    decltype(bot_sdk::InitState::map) map_;
    std::vector<World> worlds_{World{}};
    std::array<int,2> old_{-1,-1};
    std::vector<std::string> old_line_;
    int last_=0;
    int seat_, previous_holder_=-1, logs_=0;
    bool logged_holder_=false, logged_transfer_=false;
    EventHistory history_;
    static int cell(int x,int y){return y*41+x;}
    int marker(int zone) const {
        if(zone<0 || zone>=int(map_.boost_zones().size())) return -1;
        auto p=map_.boost_zones()[zone].marker;
        return cell(p.x,p.y);
    }
public:
    explicit CoreReader(const bot_sdk::InitState& init):map_(init.map),seat_(init.seat){}
    template<class S> CoreSnapshot read(const S& s) {
        const int t=s.turn;
        if(last_+1!=t) history_={};
        auto marker_pos=[&](int z) -> bot_sdk::Point {
            return z>=0 && z<int(map_.boost_zones().size()) ? map_.boost_zones()[z].marker : bot_sdk::Point{-1,-1};
        };
        const char* event="none";
        auto in=read_input(s,[&](const auto& e,const std::string& kind) {
            int et=field_turn(e,0), player=field_s(e,0);
            if(player<0) player=field_seat(e,0);
            if(et!=t && et!=t-1) return;
            if((kind=="core_pickup" || kind=="core_steal") && player!=0 && player!=1) {
                history_={}; event="missing-seat";
            } else if(kind=="core_pickup") {
                history_={}; history_.holder=player; history_.until=t+50; event="pickup";
            } else if(kind=="core_steal") {
                history_.holder=player; history_.ground=false; event="steal";
            } else if(kind=="core_overload" || kind=="core_dissipate") {
                history_={}; history_.next_spawn=et+41; event="end";
            } else if(kind=="core_spawn") {
                history_={}; history_.ground=true; history_.pos=field_pos(e,0);
                if(!on_map(history_.pos)) history_.pos=marker_pos(field_zone_idx(e,0));
                event="spawn";
            }
        },0);
        // Advance public movement history even when a direct snapshot is available.
        CoreSnapshot result=infer(s);
        const char* src=result.state.empty() ? "unknown" : "movement";
        auto& c=in.core;
        auto pos=on_map(c.pos) ? c.pos : marker_pos(in.zone);
        if(std::string(in.events)!="available") history_={};
        if(history_.holder>=0 && history_.until>t) {
            int h=history_.holder;
            result={"held",h,history_.until-t,0,{s.beams[h].x,s.beams[h].y}}; src="events";
        } else if(history_.holder>=0 && history_.until==0 && s.beams[history_.holder].alive) {
            int h=history_.holder;
            result={"held",h,result.holder==h ? result.hold_left : 0,0,{s.beams[h].x,s.beams[h].y}};
            src="events-partial";
        } else if(history_.ground && on_map(history_.pos)) {
            result={"on_ground",-1,0,0,history_.pos}; src="events";
        } else if(history_.next_spawn>t) {
            const int wait=history_.next_spawn-t;
            const auto forecast_pos=wait<=20 && result.state=="forecast" ? result.pos : bot_sdk::Point{-1,-1};
            result={wait<=20?"forecast":"cooldown",-1,0,wait,forecast_pos};
            src=wait<=20 ? "events-timer" : "events";
        }
        if((c.state=="held" || (c.state.empty() && c.hold_left>0)) && (c.holder==0 || c.holder==1)) {
            int h=c.holder;
            int left=c.hold_left>0 ? c.hold_left : result.holder==h ? result.hold_left : 0;
            result={"held",h,left,0,{s.beams[h].x,s.beams[h].y}};
            src=c.hold_left>0 ? "core" : "core-partial";
            history_={}; history_.holder=h; history_.until=left>0 ? t+left : 0;
        } else if(c.state=="forecast" || c.state=="on_ground") {
            bool from_input=on_map(pos);
            if(!from_input && result.state==c.state) pos=result.pos;
            int wait=c.respawn_in>=0 ? c.respawn_in : result.state==c.state ? result.respawn_in : 0;
            result={c.state,-1,0,wait,pos};
            src=on_map(c.pos) ? "core" : from_input ? "core-zone" : "core-partial";
            history_={};
            if(c.state=="on_ground") { history_.ground=true; history_.pos=pos; }
        } else if(c.state=="cooldown" && c.respawn_in>0) {
            result={"cooldown",-1,0,c.respawn_in,{-1,-1}}; src="core";
            history_={}; history_.next_spawn=t+c.respawn_in;
        }
        bool held=result.holder>=0;
        bool first=held && !logged_holder_;
        bool transfer=held && previous_holder_>=0 && previous_holder_!=result.holder && !logged_transfer_;
        if(logs_<6 && (t==1 || t==100 || t==120 || t==150 || first || transfer)) {
            std::fprintf(stderr,"[YYCORE3] t=%d seat=%d api=%s events=%s ev=%s raw=%s zone=%d rawxy=%d,%d rawh=%d rawleft=%d rawwait=%d src=%s state=%s xy=%d,%d h=%d left=%d wait=%d\n",
                t,seat_,in.api,in.events,event,c.state.empty()?"-":c.state.c_str(),in.zone,c.pos.x,c.pos.y,
                c.holder,c.hold_left,c.respawn_in,
                src,result.state.empty()?"unknown":result.state.c_str(),result.pos.x,result.pos.y,
                result.holder,result.hold_left,result.respawn_in);
            ++logs_;
        }
        logged_holder_|=held; logged_transfer_|=transfer; previous_holder_=result.holder;
        return result;
    }
private:
    template<class S> CoreSnapshot infer(const S& s) {
        std::array<int,2> pos;
        for(int i=0;i<2;++i) pos[i]=s.beams[i].alive ? cell(s.beams[i].x,s.beams[i].y) : -1;
        if(last_ && s.turn==last_+1) {
            std::vector<World> next;
            for(auto w:worlds_) {
                bool valid=true;
                bool picked=false;
                int start_holder=w.holder;
                for(int i=0;i<2;++i) {
                    if(old_[i]<0 || pos[i]<0) continue;
                    int dx=pos[i]%41-old_[i]%41,dy=pos[i]/41-old_[i]/41;
                    int actual=std::abs(dx)+std::abs(dy);
                    int expected=start_holder==i ? 2 : map_.move_steps(old_[i]%41,old_[i]/41);
                    if(actual!=expected){valid=false;break;}
                    int mid=old_[i]+(dx>0)-(dx<0)+41*((dy>0)-(dy<0));
                    if(w.holder<0 && last_>=w.spawn && (mid==marker(w.zone)||pos[i]==marker(w.zone))) {
                        w.holder=i;w.left=50;picked=true;
                    }
                }
                if(!valid) continue;
                if(w.holder>=0 && pos[w.holder]<0) {
                    int victim=w.holder, other=1-victim;
                    bool cut=false;
                    if(old_[other]>=0 && pos[other]>=0) {
                        int dx=pos[other]%41-old_[other]%41,dy=pos[other]/41-old_[other]/41;
                        int mid=old_[other]+(dx>0)-(dx<0)+41*((dy>0)-(dy<0));
                        for(int k:{mid,pos[other]}) cut |= old_line_[k/41][k%41]=='0'+victim;
                        // A victim can lay the cut cell during substep one.
                        if(!cut && mid!=pos[other] && old_[victim]>=0) {
                            int delta=s.beams[victim].dir=='U'?-41:s.beams[victim].dir=='D'?41:s.beams[victim].dir=='L'?-1:1;
                            cut = old_[victim]+delta==pos[other];
                        }
                    }
                    if(cut) w.holder=other;
                    else {w.holder=-1;w.spawn=last_+41;w.left=0;}
                }
                if(w.holder>=0 && !picked && --w.left==0) {w.holder=-1;w.spawn=last_+41;}
                next.push_back(w);
            }
            worlds_=std::move(next);
        }
        // If public observations contradict all hypotheses, use a conservative
        // one-turn estimate from off-zone two-cell movement until evidence changes.
        if(worlds_.empty()) {
            World w;w.spawn=s.turn+41;
            for(int i=0;i<2;++i) if(old_[i]>=0 && pos[i]>=0 &&
                map_.move_steps(old_[i]%41,old_[i]/41)==1 &&
                std::abs(old_[i]%41-pos[i]%41)+std::abs(old_[i]/41-pos[i]/41)==2) {
                w.holder=i;w.left=2;
            }
            worlds_.push_back(w);
        }
        std::vector<World> prepared;
        for(auto w:worlds_) {
            if(w.holder<0 && s.turn==w.spawn-20) {
                int mask=w.mask==7?0:w.mask;
                for(int z=0;z<3;++z) if(z!=w.zone && !(mask&(1<<z))) {
                    auto choice=w;choice.zone=z;choice.mask=mask|(1<<z);prepared.push_back(choice);
                }
            } else {
                if(w.holder<0 && s.turn==w.spawn && w.zone>=0) {
                    for(int i=0;i<2;++i) if(pos[i]==marker(w.zone)){w.holder=i;w.left=50;}
                }
                prepared.push_back(w);
            }
        }
        std::sort(prepared.begin(),prepared.end(),[](const World&a,const World&b){return a.key()<b.key();});
        prepared.erase(std::unique(prepared.begin(),prepared.end(),[](const World&a,const World&b){return a.key()==b.key();}),prepared.end());
        worlds_=std::move(prepared);
        old_=pos;old_line_=s.contour;last_=s.turn;
        const auto w=worlds_.front();
        for(auto other:worlds_) if(other.holder!=w.holder) return {};
        if(w.holder>=0) {
            int left=w.left;
            for(auto other:worlds_) left=std::min(left,other.left);
            return {"held",w.holder,left,0,{pos[w.holder]%41,pos[w.holder]/41}};
        }
        for(auto other:worlds_) if(other.zone!=w.zone || other.spawn!=w.spawn) return {};
        int wait=std::max(0,w.spawn-s.turn);
        if(wait>20 || w.zone<0) return {"cooldown",-1,0,wait,{-1,-1}};
        if(marker(w.zone)<0) return {};
        return {wait?"forecast":"on_ground",-1,0,wait,map_.boost_zones()[w.zone].marker};
    }
};
}
