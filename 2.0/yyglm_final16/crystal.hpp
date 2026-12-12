#pragma once
#include <algorithm>
#include <array>
#include <vector>

namespace crystal {
constexpr int states = 41*41*4;
constexpr int never = 10000;

// State = landing cell and incoming heading. Times count half-turns.
// Layer 0 permits a first-step pickup. Positive layers require waiting
// until preparation, when only the preceding landing can earn the core.
struct Access {
    using Layer = std::array<short,states>;
    std::vector<Layer> layers;
    template<class Move>
    void build(const Move (*moves)[4], int marker) {
        std::array<bool,41*41> targets{};
        if (marker>=0 && marker<int(targets.size())) targets[marker]=true;
        build(moves,targets,20);
    }
    template<class Move>
    void build(const Move (*moves)[4], const std::array<bool,41*41>& targets, int max_wait) {
        layers.resize(max_wait+1);
        auto& ground = layers[0];
        ground.fill(never);
        std::vector<std::vector<int>> incoming(states);
        std::vector<int> queue;
        for(int key=0;key<states;++key) {
            for(int d=0;d<4;++d) {
                if(d==((key%4)^1)) continue;
                auto m=moves[key/4][d];
                if(m.last<0) continue;
                incoming[m.last*4+d].push_back(key);
                int cost=targets[m.first] ? 1 : targets[m.last] ? 2 : never;
                if(cost<ground[key]) {
                    if(ground[key]==never) queue.push_back(key);
                    ground[key]=short(cost);
                }
            }
        }
        std::stable_sort(queue.begin(),queue.end(),[&](int a,int b){return ground[a]<ground[b];});
        for(size_t i=0;i<queue.size();++i) {
            int key=queue[i];
            for(int prev:incoming[key]) if(ground[prev]==never) {
                ground[prev]=short(ground[key]+2);
                queue.push_back(prev);
            }
        }
        for(int wait=1;wait<=max_wait;++wait) {
            auto& layer=layers[wait];
            layer.fill(never);
            for(int key=0;key<states;++key) {
                int cost=wait==1 && targets[key/4] ? 2 : 2+layers[wait-1][key];
                for(int prev:incoming[key]) if(cost<layer[prev]) layer[prev]=short(cost);
            }
        }
    }
    int eta(int cell,int heading,int wait) const {
        if(cell<0 || cell>=41*41 || heading<0 || heading>=4 || wait<0 || wait>=int(layers.size())) return never;
        return layers[wait][cell*4+heading];
    }
};

struct Rotation {
    int used=0, last=-1, spawn=-1;
    void observe(int zone,int turn) {
        if(zone<0 || zone>=3 || turn<=spawn) return;
        if(used==7) used=0;
        used|=1<<zone;
        last=zone;
        spawn=turn;
    }
    int candidates() const {
        if(last<0) return 7;
        return 7^(used==7 ? 1<<last : used);
    }
};
}
