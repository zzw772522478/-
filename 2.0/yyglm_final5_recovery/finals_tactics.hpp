#pragma once
#include <algorithm>
#include <array>
#include <cstdlib>

#ifndef FINALS_CORE_RACE
#define FINALS_CORE_RACE 1
#endif
#ifndef FINALS_LOSS_GUARD
#define FINALS_LOSS_GUARD 1
#endif
#ifndef FINALS_TACTICAL_BUDGET
#define FINALS_TACTICAL_BUDGET 1
#endif
#ifndef FINAL5_TIMED_RACE
#define FINAL5_TIMED_RACE 1
#endif

namespace finals_next {
constexpr int cells = 41 * 41;
constexpr int unreachable = 10000;
struct Route {
    int arrival = unreachable;   // Times are counted in movement substeps.
    int exit = unreachable;      // Turns to reach secured ground after pickup.
    int exposure = unreachable;
};

// Preparation precedes both movement substeps. There is no wait command.
// Enumerate the short prefix so a visit before spawn cannot win a race unless
// the beam actually ends the preceding turn on the marker.
template<class Move>
Route timed_approach(const Move (*normal)[4], const Move (*powered)[4],
                     const int* owner,const int* trail,int side,int start,
                     int heading,int first_direction,int target,int forecast) {
    Route best;
    std::array<bool,cells> drawn{};
    auto visit=[&](auto&& self,int cell,int dir,int depth,int exposed)->void {
        if(depth==6 || depth*2>=best.arrival) return;
        for(int d=0;d<4;++d) {
            if(d==(dir^1) || (depth==0 && first_direction>=0 && first_direction!=d)) continue;
            const auto m=normal[cell][d];
            if(m.last<0 || trail[m.first]==side || trail[m.last]==side || drawn[m.first] || drawn[m.last]) continue;
            const int turns=depth+1;
            const int open=exposed+(owner[m.first]!=side)+(m.last!=m.first && owner[m.last]!=side);
            const bool camp=turns==forecast && m.last==target;
            const bool pickup=turns>forecast && (m.first==target || m.last==target);
            const bool first_open=owner[m.first]!=side, last_open=owner[m.last]!=side;
            if(first_open) drawn[m.first]=true;
            if(last_open) drawn[m.last]=true;
            if(camp || pickup) {
                int exit=last_open ? unreachable : 0;
                if(last_open) for(int e=0;e<4;++e) {
                    const auto back=powered[m.last][e];
                    if(e==(d^1) || back.last<0 || trail[back.first]==side || trail[back.last]==side ||
                       drawn[back.first] || drawn[back.last]) continue;
                    exit=std::min(exit,owner[back.last]==side ? 1 : 3);
                }
                const int arrival=camp ? forecast*2 : depth*2+(m.first==target ? 1 : 2);
                if(exit<unreachable && (arrival<best.arrival ||
                   (arrival==best.arrival && exit+open<best.exit+best.exposure))) best={arrival,exit,open};
            } else if(open<=3) {
                self(self,m.last,d,turns,open);
            }
            if(first_open) drawn[m.first]=false;
            if(last_open) drawn[m.last]=false;
        }
    };
    visit(visit,start,heading,0,0);
    return best;
}

// At most six turns. States are keyed by landing and heading; rear moves are
// disallowed. A pickup on the first substep still has to finish the old move.
template<class Move>
Route approach(const Move (*normal)[4], const Move (*powered)[4],
               const int* owner, const int* trail, int side, int start,
               int direction, int first_direction, int target, int forecast,bool timed=true) {
    if (FINAL5_TIMED_RACE && timed && forecast>0)
        return timed_approach(normal,powered,owner,trail,side,start,direction,first_direction,target,forecast);
    struct Node { int cell, dir, turns, open; };
    std::array<Node, cells * 4> queue{};
    std::array<bool, cells * 4> seen{};
    int head = 0, tail = 1;
    queue[0] = {start, direction, 0, 0};
    seen[start * 4 + direction] = true;
    Route best;
    while (head < tail) {
        const auto node = queue[head++];
        if (node.turns >= 6 || node.turns * 2 >= best.arrival) continue;
        for (int d = 0; d < 4; ++d) {
            if (d == (node.dir ^ 1) ||
                (!node.turns && first_direction >= 0 && d != first_direction)) continue;
            const auto m = normal[node.cell][d];
            if (m.last < 0 || trail[m.first] == side || trail[m.last] == side) continue;
            const int open = node.open + (owner[m.first] != side)
                + (m.last != m.first && owner[m.last] != side);
            const int next_turn = node.turns + 1;
            if (m.first == target || m.last == target) {
                int exit = owner[m.last] == side ? 0 : unreachable;
                for (int e = 0; e < 4; ++e) {
                    if (e == (d ^ 1)) continue;
                    const auto step = powered[m.last][e];
                    if (step.last < 0 || trail[step.first] == side || trail[step.last] == side ||
                        (owner[m.first] != side && (step.first == m.first || step.last == m.first))) continue;
                    const int cost = owner[step.first] == side || owner[step.last] == side ? 1 : 3;
                    exit = std::min(exit, cost);
                }
                const int touch = node.turns * 2 + (m.first == target ? 1 : 2);
                const int arrival = std::max(touch, forecast * 2);
                // An early path is staging advice. Stay on secured ground
                // while waiting for the announced crystal.
                if (touch < forecast * 2 && owner[m.last] != side) exit = unreachable;
                if (exit < unreachable && (arrival < best.arrival ||
                    (arrival == best.arrival && exit + open < best.exit + best.exposure)))
                    best = {arrival, exit, open};
            }
            const int key = m.last * 4 + d;
            // Long exposed routes stay with the parent strategy's loop planner.
            if (open <= 3 && !seen[key]) {
                seen[key] = true;
                queue[tail++] = {m.last, d, next_turn, open};
            }
        }
    }
    return best;
}

template<class Move>
int core_move(const Move (*normal)[4], const Move (*powered)[4], const int* owner,
              const int* trail, int me, int us, int heading, int them, int enemy_heading,
              int target, int forecast, int planned, int remaining,bool timed=true) {
    if (target < 0 || forecast > 5 || remaining < 12 || owner[us] != me) return planned;
    auto distance = [](int a, int b) {
        return std::abs(a / 41 - b / 41) + std::abs(a % 41 - b % 41);
    };
    if (distance(us, target) > 10) return planned;
    // For nearby rivals use their step-aware route. Fall back to a geometric
    // lower bound where the short search cannot produce an exit.
    int rival = unreachable;
    if (them >= 0) {
        rival = std::max(distance(them, target), forecast * 2);
        const auto route = approach(normal, powered, owner, trail, me ^ 1,
                                    them, enemy_heading, -1, target, forecast,timed);
        if (route.arrival < unreachable) rival = route.arrival;
    }
    int chosen = planned, best = 0;
    for (int d = 0; d < 4; ++d) {
        const auto route = approach(normal, powered, owner, trail, me, us, heading, d, target, forecast,timed);
        if (route.arrival >= unreachable || route.exit > 1 || route.arrival > rival) continue;
        const int value = 19 - route.arrival - 3 * route.exit - 2 * route.exposure
            + (d == planned ? 3 : 0) - (route.arrival == rival ? 4 : 0);
        if (value > best) { best = value; chosen = d; }
    }
    return chosen;
}

template<class Move>
bool critical(const Move (*our_moves)[4], const Move (*their_moves)[4],
              const int* trail, int me, int us, int heading,
              int them, int enemy_heading, int core) {
    if (them < 0) return false;
    const int distance = std::abs(us / 41 - them / 41) + std::abs(us % 41 - them % 41);
    if (distance <= 4) return true;
    for (int d = 0; d < 4; ++d) {
        for (int s = 0; s < 2; ++s) {
            if (d == ((s ? enemy_heading : heading) ^ 1)) continue;
            const auto m = s ? their_moves[them][d] : our_moves[us][d];
            for (int k : {m.first, m.last})
                if (k >= 0 && (trail[k] == (me ^ s ^ 1) || k == core)) return true;
        }
    }
    return false;
}
}
