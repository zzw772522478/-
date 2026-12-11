#include "../yyglm_final_next/finals_tactics.hpp"
#include <algorithm>
#include <cassert>
#include <iostream>

namespace {
struct Move { int first, last; };
Move normal[finals_next::cells][4];
Move powered[finals_next::cells][4];
int owner[finals_next::cells], trail[finals_next::cells];

int cell(int x, int y) { return y * 41 + x; }

void setup() {
    const int dx[] = {0, 0, -1, 1};
    const int dy[] = {-1, 1, 0, 0};
    auto at = [](int x, int y) {
        return x >= 0 && y >= 0 && x < 41 && y < 41 ? cell(x, y) : -1;
    };
    for (int k = 0; k < finals_next::cells; ++k) {
        for (int d = 0; d < 4; ++d) {
            int x = k % 41, y = k / 41;
            int first = at(x + dx[d], y + dy[d]);
            normal[k][d] = {first, first};
            powered[k][d] = {first, at(x + 2 * dx[d], y + 2 * dy[d])};
        }
    }
    std::fill_n(owner, finals_next::cells, -1);
    std::fill_n(trail, finals_next::cells, -1);
}
}

int main() {
    setup();
    const int start = cell(10, 10), target = cell(11, 10);
    owner[start] = owner[cell(11, 12)] = 0;
    auto route = finals_next::approach(normal, powered, owner, trail, 0, start, 0, 3, target, 0);
    assert(route.arrival == 1 && route.exit == 1);
    assert(finals_next::core_move(normal, powered, owner, trail, 0,
                                  start, 0, -1, 2, target, 0, 0, 30) == 3);
    assert(finals_next::core_move(normal, powered, owner, trail, 0,
                                  start, 0, -1, 2, target, 0, 0, 9) == 0);
    trail[cell(11, 11)] = 0;
    route = finals_next::approach(normal, powered, owner, trail, 0, start, 0, 3, target, 0);
    assert(route.exit == 3);
    trail[cell(11, 11)] = -1;
    normal[start][3] = {target, -1};
    assert(finals_next::core_move(normal, powered, owner, trail, 0,
                                  start, 0, -1, 2, target, 0, 0, 30) == 0);
    assert(!finals_next::critical(normal, powered, trail, 0, start, 0, cell(20, 20), 2, -1));
    trail[cell(18, 20)] = 0;
    assert(finals_next::critical(normal, powered, trail, 0, start, 0, cell(20, 20), 2, -1));
    std::cout << "seven core race and tactical contact checks passed\n";
}
