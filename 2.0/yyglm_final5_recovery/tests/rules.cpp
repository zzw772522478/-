#include "../strategy.hpp"
#include <cassert>
#include <iostream>

namespace yyglm {
struct RulesTest {
    static int cell(int x, int y) { return y * SIDE + x; }

    static void run() {
        {
            // A one-way corridor: only our first command crosses the marker.
            // It cannot be picked up two turns later by waiting on a different cell.
            Move normal[CELLS][4], powered[CELLS][4];
            int owner[CELLS]{}, trail[CELLS];
            std::fill_n(trail,CELLS,-1);
            for(int k=0;k<CELLS;++k) for(int d=0;d<4;++d)
                normal[k][d]=powered[k][d]={-1,-1};
            normal[20][3]={21,22};
            normal[22][3]={23,24};
            auto race=[&](int marker,int wait) {
                return finals_next::timed_approach(normal,powered,owner,trail,0,20,3,3,marker,wait);
            };
            assert(race(21,2).arrival==finals_next::unreachable);
            assert(race(22,1).arrival==2); // Ends the preceding turn on the marker.
            assert(race(23,1).arrival==3); // First substep after spawn.
        }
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
        {
            // Land on the forecast point before preparation: this closure scores
            // without the bonus. With the point already on the ground it earns it.
            auto main = std::make_unique<Strategy>(init);
            main->update_recovery_(-79,true);
            assert(!main->recovery_);
            main->update_recovery_(-80,false);
            assert(main->recovery_);
            main->update_recovery_(0,false);
            assert(main->recovery_);
            main->update_recovery_(0,true);
            assert(!main->recovery_ && main->settings_.enemy_weight==Settings{}.enemy_weight);
            main->update_recovery_(-100,true);
            main->my_cell_=cell(18,20);
            main->my_dir_=3;
            main->existing_trail_={main->my_cell_};
            main->core_cell_=cell(19,20);
            std::fill_n(main->owner_,CELLS,-1);
            std::fill_n(main->trail_,CELLS,-1);
            std::fill_n(main->enemy_touch_,CELLS,UNREACHABLE);
            main->owner_[main->core_cell_]=0;
            Plan p;
            p.count=1;
            p.legs[0]={3,1};
            Loop loop;
            main->core_forecast_=1;
            assert(main->simulate_loop_(p,loop) && loop.picked==bool(FINAL4_FORECAST) && !loop.held_at_closure);
            main->core_forecast_=2;
            assert(main->simulate_loop_(p,loop) && !loop.picked && !loop.held_at_closure);
            main->core_forecast_=0;
            main->core_ground_=true;
            assert(main->simulate_loop_(p,loop) && loop.picked && loop.held_at_closure);
        }
    }
};
}

int main() {
    yyglm::RulesTest::run();
    std::cout << "yyglm_final5: finals and forecast timing fixtures passed\n";
}
