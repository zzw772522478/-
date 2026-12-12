// Keep rule checks active even when compiled with the release flags.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "../strategy.hpp"
#include <cassert>
#include <iostream>

namespace yyglm {
struct RulesTest {
    static int cell(int x, int y) { return y * SIDE + x; }

    static void run() {
        {
            static Move normal[CELLS][4];
            for(int k=0;k<CELLS;++k) for(int d=0;d<4;++d)
                normal[k][d]={-1,-1};
            normal[20][3]={21,22};
            normal[22][3]={23,24};
            crystal::Access access;
            access.build(normal,21);
            assert(access.eta(20,3,0)==1);
            assert(access.eta(20,3,1)==crystal::never);
            assert(access.eta(20,2,0)==crystal::never);
            access.build(normal,22);
            assert(access.eta(20,3,1)==2);
            access.build(normal,23);
            assert(access.eta(20,3,1)==3);
            assert(access.eta(20,3,2)==crystal::never);
            crystal::Rotation group;
            group.observe(2,120);
            group.observe(2,120);
            assert(group.candidates()==3);
            group.observe(0,211);
            assert(group.candidates()==2);
            group.observe(1,302);
            assert(group.candidates()==5);
            group.observe(0,393);
            assert(group.candidates()==6);
        }
        bot_sdk::InitState init{};
        init.seat = 0;
        init.max_turns = 600;
        std::vector<std::string> terrain(SIDE, std::string(SIDE, '.'));
        terrain[10][9] = '#';
        terrain[9][8] = '*';
        terrain[9][9] = '3';
        init.map = {SIDE, "prelim", "fixture", terrain, {{{4, 4}, {36, 36}}}, {}};
        auto planner = std::unique_ptr<Strategy>(new Strategy(init, false));
        {
            assert(planner->terrain_[cell(8,9)]==Triple);
            assert(planner->terrain_[cell(9,9)]==Triple);
            assert(planner->terrain_[cell(9,10)]==Wall);
            planner->owner_[cell(9,9)]=1;
            assert(planner->score_of_cell_(cell(9,9))==6);
            planner->owner_[cell(9,9)]=-1;
        }
        {
            auto accel=init;
            auto tiles=terrain;
            accel.map={SIDE,"finals","boost",tiles,{{{4,4},{36,36}}},
                       {{{20,20},{{20,20}}}}};
            auto q=std::make_unique<Strategy>(accel);
            const auto edge=q->tables_[0][cell(20,20)][3];
            assert(edge.first==cell(21,20) && edge.last==cell(22,20));
            assert(q->tables_[0][cell(19,20)][3].last==cell(20,20));
            assert(q->tables_[1][cell(19,20)][3].last==cell(21,20));
            q->my_cell_=cell(20,20); q->my_dir_=3;
            q->trail_[q->my_cell_]=0;
            q->existing_trail_={q->my_cell_};
            q->owner_[cell(21,20)]=0;
            Plan p; p.count=1; p.legs[0]={3,1};
            Loop l;
            assert(q->simulate_loop_(p,l));
            assert(l.close_cell==cell(21,20) && l.close_tick==1 && l.landing==cell(22,20));
            q->trail_[cell(22,20)]=0;
            assert(q->simulate_loop_(p,l));
            q->trail_[cell(22,20)]=1;
            assert(!q->simulate_loop_(p,l));
        }
        {
            auto q=std::make_unique<Strategy>(init);
            q->opp_alive_=false; q->opp_restart_=1;
            q->prepare_distances_();
            assert(q->enemy_touch_[q->spawn_[1]]>q->opp_restart_);
            assert(q->enemy_touch_[cell(36,37)]==2);
            q->remaining_=1;
            Strategy::DuelBoard b{};
            q->lead_turn_diff_=-1;
            assert(q->outcome_value_({false,false},b)<0);
            q->lead_turn_diff_=1;
            assert(q->outcome_value_({false,false},b)>0);
            b.lead=-1;
            assert(q->outcome_value_({false,false},b)<0);
        }
        {
            struct Event { std::string t; int turn; int s=-1, seat=-1; };
            struct EventState : bot_sdk::TurnState {
                struct { std::vector<Event> events; } finals;
            };
            EventState state{};
            state.turn=120;
            state.owner=state.contour=std::vector<std::string>(SIDE,std::string(SIDE,'.'));
            state.finals.events={{"core_pickup",120,0}};
            CoreReader reader(init);
            auto core=reader.read(state);
            assert(core.holder==0 && core.hold_left==50);
            state.turn=121;
            state.finals.events={{"core_steal",120,-1,1}};
            core=reader.read(state);
            assert(core.holder==1 && core.hold_left==49);
        }
        {
            auto bot = std::unique_ptr<Strategy>(new Strategy(init,false));
            bot->opp_cell_ = cell(29,36);
            bot->opp_dir_ = 3;
            bot->opp_trail_len_ = 2;
            bot->trail_[cell(28,36)] = bot->trail_[cell(29,36)] = 1;
            bot->owner_[cell(36,36)] = 1;
            for (int power : {0, 1, 5}) {
                bot->holder_ = power ? 1 : -1;
                bot->hold_left_ = power;
                bot->prepare_distances_();
                assert(bot->enemy_touch_[cell(36,36)] == std::min(bot->enemy_home_turn_, RESTART_DELAY + bot->respawn_touch_[cell(36,36)]));
                assert(bot->enemy_home_turn_ == (power==0 ? 7 : power==1 ? 6 : 4));
            }
        }
        {
            auto b=std::make_unique<Strategy>(init);
            b->my_cell_=cell(18,20); b->my_dir_=3;
            b->existing_trail_={b->my_cell_}; b->trail_[b->my_cell_]=0;
            b->core_cell_=cell(19,20); b->owner_[b->core_cell_]=0;
            b->core_forecast_=1; b->remaining_=2;
            Plan plan; plan.count=1; plan.legs[0]={3,1};
            Loop l;
            assert(b->simulate_loop_(plan,l) && l.picked && !l.held_at_closure);
            b->remaining_=1;
            assert(b->simulate_loop_(plan,l) && !l.picked);
            b->active_zone_=0; b->target_access_cell_=b->core_cell_; b->core_forecast_=0;
            b->target_access_.build(b->tables_[0],b->core_cell_);
            b->rival_pickup_=3;
            assert(b->rival_path_(cell(17,20),3,0,false));
            b->trail_[cell(18,20)]=1;
            assert(!b->rival_path_(cell(17,20),3,0,false));
            b->remaining_=2;
            Strategy::DuelBoard parent{};
            parent.holder=0; parent.hold_left=50;
            auto child=parent; child.hold_left=49;
            assert(b->outcome_value_({false,false},child,&parent)==0);
            child.holder=1;
            assert(b->outcome_value_({true,false},child,&parent)<-2.9);
        }
        {
            auto b=std::make_unique<Strategy>(init);
            b->my_cell_=cell(18,20); b->my_dir_=3;
            b->opp_cell_=cell(20,20); b->opp_dir_=2;
            b->opp_alive_=b->has_observation_=true;
            b->remaining_=50; b->base_diff_=400;
            b->budget_ms_=100;
            b->turn_start_=Strategy::Clock::now();
            auto board=b->current_board_();
            assert(b->survive_(board,3,1)==0);
            assert(b->survive_(board,0,1)==1);
            b->budget_ms_=0;
            assert(b->survive_(board,0,1)==-1);
            b->budget_ms_=100;
            b->core_cell_=cell(19,20);
            b->active_zone_=0; b->target_access_cell_=b->core_cell_;
            b->target_access_.build(b->tables_[0],b->core_cell_);
            b->core_ground_=true;
            b->rival_pickup_=1;
            b->turn_start_=Strategy::Clock::now();
            assert(b->race_plan_(0)==3);
            auto solo=b->current_board_();
            b->duel_(solo,3,0,true);
            assert(solo.holder==0 && solo.trails[cell(19,20)]==0);
            solo.trails[cell(19,19)]=0;
            assert(b->duel_(solo,0,0,true)[0]);
        }
        {
            auto bot=std::make_unique<Strategy>(init);
            bot->moves_=bot->tables_[0];
            bot->preds_=bot->reverse_[0];
            bot->remaining_=100;
            bot->opp_alive_=true;
            bot->opp_trail_len_=20;
            bot->enemy_closure_=6;
            for (int x=10;x<20;++x) {
                const int k=cell(x,22);
                bot->pending_[k]=true;
                bot->owner_[k]=0;
            }
            bot->prepare_intercept_();
            assert(bot->forecast_land_loss_==10);
            bot->projected_turns_=8;
            bot->projected_swing_=50;
            for (int x=10;x<20;++x)
                bot->projected_claim_[cell(x,22)]=true;
            bot->owner_[cell(10,22)]=-1;
            bot->prepare_intercept_();
            assert(bot->forecast_land_loss_==9);
            assert(bot->intercept_deadline_==8);
            bot->opp_alive_=false;
            bot->prepare_intercept_();
            assert(bot->forecast_land_loss_==0);
        }
        {
            auto bot=std::make_unique<Strategy>(init);
            bot->my_cell_=cell(18,20); bot->my_dir_=3;
            bot->opp_cell_=cell(21,20); bot->opp_dir_=2;
            bot->opp_alive_=bot->has_observation_=true;
            bot->probability_[2]=1;
            bot->remaining_=50;
            bot->budget_ms_=100;
            bot->moves_=bot->tables_[0];
            bot->opp_moves_=bot->tables_[0];
            bot->active_zone_=0;
            bot->core_cell_=cell(19,20);
            bot->target_access_cell_=bot->core_cell_;
            bot->core_forecast_=1;
            bot->target_access_.build(bot->tables_[0],bot->core_cell_);
            bot->turn_start_=Strategy::Clock::now();
            assert(bot->tactical_move_(0,true)==3);
            // Contest on a shared landing. A safe turn remains available.
            bot->opp_cell_=cell(20,20);
            bot->turn_start_=Strategy::Clock::now();
            assert(bot->tactical_move_(3,true)!=3);
        }
        {
            auto cfg=init;
            cfg.map={SIDE,"finals","zones",terrain,{{{4,4},{36,36}}},
                     {{{19,20},{{19,20}}},{{21,20},{{21,20}}},{{23,20},{{23,20}}}}};
            auto q=std::make_unique<Strategy>(cfg);
            q->turn_number_=1; q->remaining_=600;
            q->my_cell_=cell(17,20); q->my_dir_=3;
            q->opp_cell_=cell(36,36); q->opp_dir_=1;
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{0,1,2}));
            Loop l; l.turns=2; l.landing=cell(19,20); l.heading=3;
            q->closure_got_={cell(19,20),cell(21,20)};
            assert(q->zone_plan_bonus_(l,50)>0);
            assert(q->zone_plan_bonus_(l,1)<=0.55);
            q->rotation_.observe(0,120);
            q->turn_number_=170; q->cooldown_=40;
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{1,2}));
            q->rotation_.observe(1,210);
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{2}));
            q->core_forecast_=20;
            q->active_zone_=1;
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{1}));
        }
        {
            auto q=std::make_unique<Strategy>(init);
            Strategy::DuelBoard b{};
            std::fill_n(b.owners,CELLS,-1);
            std::fill_n(b.trails,CELLS,-1);
            b.holder=0; b.hold_left=50; b.ground=-1; b.marker=-1;
            b.cell[0]=cell(16,20); b.cell[1]=cell(27,27);
            b.heading[0]=3; b.outside[0]=true;
            b.trails[b.cell[0]]=0;
            b.owners[cell(20,20)]=0;
            q->turn_start_=Strategy::Clock::now();
            assert(q->pickup_exit_(b,1,3,99,100)==2);
            assert(q->pickup_exit_(b,1,3,2,100)==4);
        }
        {
            auto cfg=init;
            cfg.map={SIDE,"finals","four-zones",terrain,{{{4,4},{36,36}}},
                {{{10,15},{{10,15}}},{{12,15},{{12,15}}},
                 {{14,15},{{14,15}}},{{19,20},{{19,20},{20,20},{21,20},{22,20}}}}};
            auto q=std::make_unique<Strategy>(cfg);
            bot_sdk::TurnState state{};
            state.turn=1;
            state.owner=state.contour=std::vector<std::string>(SIDE,std::string(SIDE,'.'));
            state.beams[0]={18,20,0,0,true,'R'};
            state.beams[1]={36,36,1,0,true,'D'};
            q->refresh_(state,{"cooldown",-1,0,119,{-1,-1}});
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{0,1,2,3}));
            state.turn=80;
            q->refresh_(state,{"cooldown",-1,0,30,{-1,-1}});
            q->prepare_zone_plan_();
            assert((q->zone_plan_==std::vector<int>{0,1,2,3}));
            state.turn=100;
            q->refresh_(state,{"forecast",-1,0,20,{-1,-1},3});
            q->prepare_zone_plan_();
            assert(!q->has_core_target_() && (q->zone_plan_==std::vector<int>{3}));
            Loop l;
            l.turns=1; l.landing=q->my_cell_; l.heading=q->my_dir_;
            q->closure_got_={cell(19,20)};
            const double without=q->zone_plan_bonus_(l,50);
            q->closure_got_.clear();
            assert(without>q->zone_plan_bonus_(l,50));
            q->zones_[3].owned=3;
            const double enough=q->zone_plan_bonus_(l,50);
            q->closure_got_={cell(22,20)};
            assert(q->zone_plan_bonus_(l,50)==enough);
            state.turn=119;
            q->refresh_(state,{"forecast",-1,0,1,{21,20},3});
            assert(q->active_zone_==3 && q->has_core_target_());
            assert(q->target_access_cell_==cell(21,20));
            assert(q->target_access_.eta(cell(19,20),3,1)==2);
            assert(q->target_access_.eta(cell(18,20),3,1)>2);
            q->refresh_(state,{"on_ground",-1,0,0,{21,20}});
            assert(q->active_zone_==3 && q->has_core_target_());
            q->refresh_(state,{"on_ground",-1,0,0,{20,19}});
            assert(q->active_zone_==-1 && q->has_core_target_());
            struct SparseCore {
                std::string state;
                int holder=-1, hold_left=0, respawn_in=20, zone_idx=3;
                std::optional<bot_sdk::Point> pos;
            };
            struct SparseState : bot_sdk::TurnState {
                struct { SparseCore core; } finals;
            };
            SparseState sparse;
            static_cast<bot_sdk::TurnState&>(sparse)=state;
            sparse.finals.core.state="forecast";
            CoreReader reader(cfg);
            auto core=reader.read(sparse);
            assert(core.zone_idx==3 && !on_map(core.pos));
            sparse.finals.core.pos=bot_sdk::Point{21,20};
            core=reader.read(sparse);
            assert(core.zone_idx==3 && core.pos.x==21 && core.pos.y==20);
        }
        {
            auto cfg=init;
            cfg.map={SIDE,"finals","opening",terrain,{{{4,4},{36,36}}},
                {{{21,20},{{21,20},{22,20},{23,20},{24,20}}}}};
            auto q=std::make_unique<Strategy>(cfg);
            q->my_cell_=cell(18,20); q->my_dir_=3;
            q->opp_cell_=cell(35,35); q->opp_dir_=0;
            q->turn_number_=30; q->remaining_=570;
            q->prepare_zone_plan_();
            q->closure_got_={cell(21,20),cell(22,20)};
            Loop loop;
            loop.turns=8; loop.landing=cell(22,21); loop.heading=1;
            loop.deadline=40;
            Plan plan;plan.count=1;plan.legs[0]={3,1};
            q->zone_plan_bonus_(loop,24);
            q->consider_opening_zone_(plan,loop,1.0,3);
            assert(q->opening_zone_.direction<0);
            loop.deadline=9;
            q->consider_opening_zone_(plan,loop,1.0,24);
            assert(q->opening_zone_.direction<0);
            loop.deadline=40;
            q->consider_opening_zone_(plan,loop,1.0,24);
            assert(q->opening_zone_.direction==3);
            q->opening_zone_={};q->opening_zone_score_=0;
            q->zones_[0].owned=3;
            q->consider_opening_zone_(plan,loop,1.0,24);
            assert(q->opening_zone_.direction<0);
            q->zones_[0].owned=0; q->turn_number_=99;
            q->prepare_zone_plan_();
            loop.turns=21;
            q->consider_opening_zone_(plan,loop,1.0,24);
            assert(q->opening_zone_.direction<0);
        }
        if (FINAL6_GROUND_ROUTE) {
            auto main = std::make_unique<Strategy>(init);
            main->my_cell_ = cell(18,20);
            main->my_dir_ = 3;
            main->trail_[main->my_cell_] = 0;
            main->existing_trail_ = {main->my_cell_};
            main->core_cell_ = cell(19,20);
            main->core_ground_ = true;
            main->remaining_ = 2;
            main->owner_[cell(21,20)] = 0;
            main->turn_start_ = Strategy::Clock::now();
            Choice best;
            main->search_ground_core_(best,200);
            assert(best.direction == 3);
            Loop loop;
            assert(main->simulate_loop_(best.loop,loop) && loop.picked && loop.turns == 2);
            if (FINAL8_RACE) {
                main->core_ground_ = false;
                main->core_forecast_ = 1;
                assert(main->simulate_loop_(best.loop,loop) && loop.picked && loop.held_at_closure);
                main->core_forecast_ = 2;
                assert(!main->simulate_loop_(best.loop,loop) || !loop.picked);
                main->core_ground_ = true;
                main->core_forecast_ = 0;
            }
            main->enemy_touch_[main->core_cell_] = 1;
            main->rival_pickup_ = 1;
            best = {};
            main->search_ground_core_(best,200);
            assert(best.direction == -1);
        }
        if (FINAL8_HOME) {
            auto bot = std::make_unique<Strategy>(init);
            bot->my_cell_ = cell(15,15);
            bot->my_dir_ = 3;
            bot->core_cell_ = cell(18,15);
            bot->core_forecast_ = 3;
            bot->remaining_ = 100;
            bot->turn_start_ = Strategy::Clock::now();
            bot->budget_ms_ = 200;
            for (int x=15; x<=18; ++x) bot->owner_[cell(x,15)] = 0;
            bot->prepare_core_eta_();
            if (FINAL8_STAGE) assert(bot->core_eta_[bot->my_cell_] == 3);
            assert(bot->owned_race_(Choice{}) == 3);
            bot->trail_[cell(16,15)] = 1;
            assert(bot->owned_race_(Choice{}) == -1);
            bot->trail_[cell(16,15)] = -1;
            bot->core_forecast_ = 4;
            assert(bot->owned_race_(Choice{}) == -1);
            bot->core_forecast_ = 0;
            bot->core_ground_ = true;
            assert(bot->owned_race_(Choice{}) == 3);
        }

        auto board = [] {
            Strategy::DuelBoard b{};
            b.holder = b.ground = -1;
            std::fill_n(b.owners, CELLS, -1);
            std::fill_n(b.trails, CELLS, -1);
            return b;
        };
        // §7.2 same-step cut wins over closure. A step later is too late.
        for(int part:{1,2}) for(int close:{1,2}) {
            auto b=board();
            b.cell[0]=cell(10,10); b.cell[1]=cell(25,25);
            b.outside[1]=true;
            b.trails[cell(25,25)]=b.trails[cell(10+part,10)]=1;
            b.owners[cell(25+close,25)]=1;
            b.holder=0; b.hold_left=5;
            auto fast=init;
            fast.map.boosted[cell(25,25)]=true;
            auto q=std::make_unique<Strategy>(fast);
            q->enemy_home_tick_=close;
            q->trail_[cell(10+part,10)]=1;
            assert(q->timely_cut_({cell(11,10),cell(12,10)},1)==(part<=close));
            assert(!q->timely_cut_({cell(11,10),cell(12,10)},2));
            auto down=q->duel_(b,3,3);
            assert(!down[0] && down[1]==(part<=close));
            assert((b.owners[cell(25,25)]==1)==(part>close));
        }
        {
            auto b=board();
            b.cell[0]=cell(10,10); b.cell[1]=cell(20,10);
            b.outside[0]=b.outside[1]=true;
            b.trails[cell(11,10)]=1; b.trails[cell(19,10)]=0;
            b.holder=0; b.hold_left=30;
            auto down=planner->duel_(b,3,2);
            assert(down[0] && down[1] && !b.swing && b.holder<0);
        }
        {
            auto b=board();
            b.cell[0]=cell(10,10); b.cell[1]=cell(20,10);
            b.forecast=1; b.marker=cell(11,10);
            b.owners[b.marker]=0; b.outside[0]=true;
            for(int k=5;k<=10;++k) if(k!=9) b.trails[cell(k,10)]=0;
            planner->duel_(b,3,3);
            assert(b.holder==0 && b.hold_left==50 && b.swing==5);
            planner->duel_(b,3,3);
            assert(b.cell[0]==cell(13,10) && b.hold_left==49);
        }
        {
            auto b=board();
            b.cell[0]=cell(10,10); b.cell[1]=cell(20,10);
            b.ground=cell(11,10);
            b.owners[b.ground]=0; b.outside[0]=true;
            for(int k=5;k<=10;++k) if(k!=9) b.trails[cell(k,10)]=0;
            planner->duel_(b,3,3);
            assert(b.holder==0 && b.hold_left==50 && b.swing==6);
        }
        {
            auto q=std::make_unique<Strategy>(init);
            q->opp_cell_=cell(25,25); q->opp_dir_=3;
            q->holder_=1; q->hold_left_=4;
            q->owner_[cell(27,25)]=1;
            q->trail_[cell(25,25)]=1; q->opp_trail_len_=1;
            q->trail_[cell(23,25)]=0;
            q->prepare_distances_();
            assert(q->enemy_home_tick_==2);
            q->owner_[cell(26,25)]=1;
            q->prepare_distances_();
            assert(q->enemy_home_tick_==1);
            q->opp_dir_=0;
            q->prepare_distances_();
            Loop l; l.turns=1; l.close_tick=1;
            assert(!q->cut_before_close_(l,1));
            l.close_tick=2;
            assert(q->cut_before_close_(l,1));
            q->trail_[cell(24,25)]=0;
            q->prepare_distances_(); l.close_tick=1;
            assert(q->cut_before_close_(l,1));
        }
        {
            auto q=std::make_unique<Strategy>(init);
            q->holder_=1; q->remaining_=2;
            q->owner_[cell(12,10)]=0;
            bool blocked[CELLS]{};
            std::vector<int> path;
            q->turn_start_=Strategy::Clock::now();
            q->hold_left_=2;
            assert(!q->find_escape_(cell(10,10),3,blocked,1,99,path,100));
            assert(q->find_escape_(cell(10,10),3,blocked,1,99,path,100,true));
            assert(path.size()==1 && path.front()==3);
            q->hold_left_=1;
            assert(!q->find_escape_(cell(10,10),3,blocked,1,99,path,100,true));
        }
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
    std::cout << "yyglm: finals rules and crystal timing passed\n";
}
