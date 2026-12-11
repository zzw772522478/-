#include "../strategy.hpp"
#include <cassert>
#include <iostream>

namespace yyglm {
struct RulesTest {
    static int cell(int x, int y) { return y * SIDE + x; }

    static void run() {
        bot_sdk::InitState init{};
        init.seat = 0;
        init.max_turns = 600;
        std::vector<std::string> terrain(SIDE, std::string(SIDE, '.'));
        terrain[10][9] = '#';
        init.map = {SIDE, "prelim", "fixture", terrain, {{{4, 4}, {36, 36}}}, {}};
        auto planner = std::unique_ptr<Strategy>(new Strategy(init, false));
        auto board = [] {
            Strategy::DuelBoard b{};
            b.holder = b.ground = -1;
            std::fill_n(b.owners, CELLS, -1);
            std::fill_n(b.trails, CELLS, -1);
            return b;
        };
        {
            auto b = board();
            b.cell[0] = cell(10,10); b.cell[1] = cell(12,10);
            b.owners[cell(11,10)] = 0;
            auto down = planner->duel_(b, 3, 2);
            assert(down[0] && down[1]);
        }
        {
            auto b = board();
            b.cell[0] = cell(10,10); b.cell[1] = cell(12,11);
            b.holder = 0; b.hold_left = 20;
            auto down = planner->duel_(b, 3, 0);
            assert(down[0] && down[1] && b.holder == -1);
        }
        {
            auto b = board();
            b.cell[0] = cell(2,4); b.cell[1] = cell(4,4);
            auto down = planner->duel_(b, 3, 2);
            assert(!down[0] && down[1]);
        }
        {
            auto b = board();
            b.cell[0] = cell(7,10); b.cell[1] = cell(25,25);
            b.holder = 0; b.hold_left = 5;
            b.trails[cell(8,10)] = 1;
            auto down = planner->duel_(b, 3, 3);
            assert(down[0] && down[1] && b.swing == 0 && b.holder == -1);
        }
        {
            auto b = board();
            b.cell[0] = cell(10,10); b.cell[1] = cell(25,25);
            b.holder = 1; b.hold_left = 12; b.lead = -1;
            b.trails[cell(11,10)] = b.trails[cell(25,25)] = 1;
            auto down = planner->duel_(b, 3, 3);
            assert(!down[0] && down[1] && b.holder == 0 && b.hold_left == 11 && b.swing == 8);
        }
        {
            auto b = board();
            b.cell[0] = cell(10,10); b.cell[1] = cell(25,25);
            b.ground = cell(11,10);
            planner->duel_(b, 3, 3);
            assert(b.cell[0] == cell(11,10) && b.holder == 0 && b.hold_left == 50);
            planner->duel_(b, 3, 3);
            assert(b.cell[0] == cell(13,10) && b.hold_left == 49);
        }
        {
            auto b = board();
            int hole = cell(20,20);
            for (int d=0; d<4; ++d) b.owners[planner->neighbor_(hole, d)] = 0;
            b.trails[cell(10,10)] = 0;
            planner->label_pockets_(0, b.owners, planner->pockets_);
            std::vector<int> claimed;
            planner->fill_cells_(0, b.owners, b.trails, claimed);
            assert(std::find(claimed.begin(), claimed.end(), hole) == claimed.end());
            b.trails[hole] = 0;
            planner->fill_cells_(0, b.owners, b.trails, claimed);
            assert(std::find(claimed.begin(), claimed.end(), hole) != claimed.end());
        }
    }
};
}

int main() {
    yyglm::RulesTest::run();
    std::cout << "yyglm: seven finals rule fixtures passed\n";
}
