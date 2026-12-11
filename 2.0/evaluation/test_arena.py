import unittest
from arena import Arena, SIDE, index


def fixture():
    zones = [dict(marker=(20, y), cells=[(20, y)]) for y in range(19, 22)]
    return Arena(["." * SIDE] * SIDE, [(5, 35), (35, 5)], zones, 42)


def pose(a, left, right):
    a.pos = [index(left), index(right)]
    a.direction = ["R", "L"]


def play(a, moves=("R", "L")):
    a.prepare()
    a.step(moves)


class FinalsTests(unittest.TestCase):
    def test_second_step_collision_ordinary_territory(self):
        a = fixture()
        pose(a, (10, 10), (13, 10))
        a.owner[index((12, 10))] = 1
        a.boost.add(a.pos[0])
        play(a)
        self.assertEqual(a.death, ["collision"] * 2)
        self.assertEqual(a.bonus, [0, 0])

    def test_second_step_calibration_immunity(self):
        a = fixture()
        pose(a, (33, 5), (36, 5))
        a.boost.add(a.pos[0])
        play(a)
        self.assertEqual(a.death, ["collision", None])

    def test_first_step_cut_second_step_wall(self):
        a = fixture()
        pose(a, (10, 10), (15, 15))
        a.contour[index((11, 10))] = 1
        a.walls.add(index((12, 10)))
        a.boost.add(a.pos[0])
        play(a)
        self.assertEqual(a.death, ["self_damage", "cut"])
        self.assertEqual(a.bonus, [0, 0])

    def test_simultaneous_cut_priority(self):
        a = fixture()
        pose(a, (10, 10), (15, 15))
        a.contour[index((11, 10))] = a.contour[index((14, 15))] = 1
        play(a)
        self.assertEqual(a.death, [None, "cut"])
        self.assertEqual(a.bonus, [4, 0])

    def test_comeback_bounty_and_transfer(self):
        a = fixture()
        pose(a, (10, 10), (15, 15))
        for x in range(25):
            a.contour[index((x, 10))] = 1
        a.score = [9, 10]
        a.state, a.holder, a.hold_left = "held", 1, 4
        play(a)
        self.assertEqual(a.bonus, [80, 0])
        self.assertEqual((a.holder, a.hold_left), (0, 3))

    def test_move_pickup_closure_and_duration(self):
        a = fixture()
        pose(a, (19, 20), (30, 10))
        a.zone, a.state, a.respawn_in = 1, "on_ground", 0
        a.owner[index((20, 20))] = 0
        for x in range(16, 20):
            a.contour[index((x, 20))] = 0
        play(a)
        self.assertEqual(a.pos[0], index((20, 20)))
        self.assertEqual((a.holder, a.hold_left, a.bonus[0]), (0, 50, 1))
        play(a)
        self.assertEqual(a.pos[0], index((22, 20)))
        self.assertEqual(a.hold_left, 49)

    def test_forecast_spawn_and_prepare_pickup(self):
        a = fixture()
        for _ in range(99):
            play(a)
        a.prepare()
        self.assertEqual((a.turn, a.state, a.respawn_in), (100, "forecast", 20))
        a.step(["U", "D"])
        for _ in range(19):
            play(a)
        a.pos[0] = a.markers[a.zone]
        a.restart[0] = 0
        a.prepare()
        self.assertEqual((a.turn, a.state, a.holder), (120, "held", 0))
        a.step(["R", "L"])
        self.assertEqual(a.hold_left, 49)

    def test_holes_and_common_candidates(self):
        a = fixture()
        for x in range(10, 16):
            for y in range(10, 16):
                if x in (10, 15) or y in (10, 15):
                    a.owner[index((x, y))] = 0
        a.contour[index((8, 8))] = 0
        a.closure([0])
        self.assertEqual(a.owner[index((12, 12))], -1)
        a.contour[index((11, 11))] = 0
        a.contour[index((12, 12))] = 1
        a.closure([0, 1])
        self.assertEqual(a.owner[index((11, 11))], 0)
        self.assertEqual(a.owner[index((12, 12))], -1)

    def test_simultaneous_cross_cuts_no_reward_or_transfer(self):
        a = fixture()
        pose(a, (10, 10), (15, 15))
        a.state, a.holder, a.hold_left = "held", 0, 8
        a.contour[index((11, 10))] = 1
        a.contour[index((14, 15))] = 0
        play(a)
        self.assertEqual(a.death, ["cut", "cut"])
        self.assertEqual((a.bonus, a.state, a.respawn_in), ([0, 0], "cooldown", 40))

    def test_collision_precedes_cut(self):
        a = fixture()
        pose(a, (10, 10), (12, 10))
        a.contour[index((11, 10))] = 1
        play(a)
        self.assertEqual((a.death, a.bonus), (["collision", "collision"], [0, 0]))

    def test_neutral_hole_separated_by_wall(self):
        a = fixture()
        for x in range(10, 16):
            for y in range(10, 16):
                k = index((x, y))
                if x in (10, 15) or y in (10, 15):
                    a.owner[k] = 0
                elif x == 13:
                    a.walls.add(k)
        a.contour[index((12, 12))] = 0
        a.closure([0])
        self.assertEqual(a.owner[index((11, 12))], 0)
        self.assertEqual(a.owner[index((14, 12))], -1)

    def test_overload_cooldown_and_forecast(self):
        a = fixture()
        a.holder, a.hold_left, a.state = 0, 1, "held"
        a.zone = 0
        play(a)
        self.assertEqual((a.state, a.respawn_in), ("cooldown", 40))
        for _ in range(20):
            play(a)
        a.prepare()
        self.assertEqual((a.state, a.respawn_in), ("forecast", 20))
        a.step(["U", "D"])
        for _ in range(19):
            play(a)
        a.prepare()
        self.assertEqual(a.state, "on_ground")

    def test_repair_under_stationary_enemy_after_first_step_capture(self):
        a = fixture()
        pose(a, (9, 10), (13, 10))
        # Player 1 enters owned land on step one, loses it to a simultaneous close.
        # The first player returns home, then continues into neutral space.
        a.boost.add(a.pos[0])
        for x in range(10, 15):
            for y in range(8, 13):
                k = index((x, y))
                if x in (10, 14) or y in (8, 12):
                    a.contour[k] = 0
        a.owner[index((10, 10))], a.contour[index((10, 10))] = 0, -1
        a.owner[index((12, 10))] = 1
        play(a)
        self.assertEqual(a.owner[index((12, 10))], 0)
        self.assertEqual(a.contour[index((12, 10))], 1)

    def test_restart_contour_and_occupant(self):
        for occupant in (False, True):
            with self.subTest(occupant=occupant):
                a = fixture()
                a.pos[0], a.restart[0] = -1, 3
                for _ in range(2):
                    play(a)
                    self.assertEqual(a.pos[0], -1)
                a.contour[a.spawn[0]] = 1
                if occupant:
                    a.pos[1] = a.spawn[0] + 2
                    a.direction[1] = "L"
                    a.state, a.holder, a.hold_left = "held", 1, 8
                    a.contour[a.spawn[0]] = -1
                play(a)
                self.assertEqual(a.pos[0], a.spawn[0])
                self.assertEqual(a.contour[a.spawn[0]], -1 if occupant else 1)
                if occupant:
                    self.assertEqual((a.death[1], a.respawn_in), ("restart", 40))


if __name__ == "__main__":
    unittest.main()
