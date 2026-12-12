#pragma once
#include <algorithm>
#include <array>
#include <cstdlib>

#ifndef FINALS_LOSS_GUARD
#define FINALS_LOSS_GUARD 1
#endif
#ifndef FINALS_TACTICAL_BUDGET
#define FINALS_TACTICAL_BUDGET 1
#endif

namespace finals_next {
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
