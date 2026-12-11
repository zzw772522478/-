"""Local reference implementation of finals movement and scoring (§3–7)."""
import random

SIDE = 41
SIZE = SIDE * SIDE
OPPOSITE = dict(U="D", D="U", L="R", R="L")
NEXT = [{d: n for d, n, ok in (
    ("U", k - SIDE, k >= SIDE), ("D", k + SIDE, k < SIZE - SIDE),
    ("L", k - 1, k % SIDE > 0), ("R", k + 1, k % SIDE < SIDE - 1)) if ok}
    for k in range(SIZE)]
BORDER = {k for k in range(SIZE) if len(NEXT[k]) < 4}
ALL = set(range(SIZE))


def index(point):
    x, y = point
    return y * SIDE + x


def reachable(starts, allowed):
    seen = starts & allowed
    stack = list(seen)
    while stack:
        for n in NEXT[stack.pop()].values():
            if n in allowed and n not in seen:
                seen.add(n)
                stack.append(n)
    return seen


class Arena:
    def __init__(self, terrain, spawns, zones, seed):
        self.terrain = "".join(terrain)
        self.spawn = list(map(index, spawns))
        self.pos = self.spawn.copy()
        self.markers = [index(z["marker"]) for z in zones]
        self.boost = {index(p) for z in zones for p in z["cells"]}
        self.walls = {k for k, c in enumerate(self.terrain) if c == "#"}
        self.face = [3 if c in ("*", "3") else 1 for c in self.terrain]
        self.owner = [-1] * SIZE
        self.contour = [-1] * SIZE
        self.protected = [-1] * SIZE
        for s, center in enumerate(self.spawn):
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    k = center + dy * SIDE + dx
                    self.owner[k] = self.protected[k] = s
        self.direction = ["U", "D"]
        self.restart = [0, 0]
        self.score = [9, 9]
        self.lead = [0, 0]
        self.bonus = [0, 0]
        self.events = []
        self.turn = 0
        self.prepared = False
        self.rng = random.Random(seed)
        self.sequence = []
        self.zone = -1
        self.holder = -1
        self.hold_left = 0
        self.respawn_in = 119
        self.state = "cooldown"
        self.death = [None, None]

    @property
    def core(self):
        k = -1
        if self.state in ("forecast", "on_ground"):
            k = self.markers[self.zone]
        elif self.holder >= 0:
            k = self.pos[self.holder]
        return dict(state=self.state, pos=None if k < 0 else [k % SIDE, k // SIDE],
                    holder=self.holder, hold_left=self.hold_left, respawn_in=self.respawn_in,
                    zone_idx=self.zone if self.state in ("forecast", "on_ground") else -1)

    def event(self, kind, **kwargs):
        self.events.append(dict(type=kind, turn=self.turn, **kwargs))

    def pickup(self, s):
        self.state, self.holder, self.hold_left = "held", s, 50
        self.event("core_pickup", seat=s)

    def cooldown(self, kind):
        self.event(kind, seat=self.holder)
        self.state, self.holder, self.hold_left = "cooldown", -1, 0
        self.respawn_in = 40
        self.new_cooldown = True

    def prepare(self):
        if self.prepared or self.turn >= 600:
            raise RuntimeError("prepare called outside next turn")
        self.prepared = True
        self.turn += 1
        if self.state == "cooldown" and self.respawn_in <= 20:
            if not self.sequence:
                group = list(range(3))
                self.rng.shuffle(group)
                while group[0] == self.zone:
                    self.rng.shuffle(group)
                self.sequence = group
            self.zone = self.sequence.pop(0)
            self.state = "forecast"
        if self.state == "forecast" and self.respawn_in == 0:
            self.state = "on_ground"
            self.event("core_spawn", zone_idx=self.zone)
            if self.markers[self.zone] in self.pos:
                self.pickup(self.pos.index(self.markers[self.zone]))
        return self.turn

    def closure(self, closing):
        candidates, excluded = [set(), set()], [set(), set()]
        for s in closing:
            open_cells = {k for k in ALL if self.owner[k] != s}
            capturable = {k for k in open_cells if self.protected[k] == -1 and k not in self.walls}
            line = {k for k in ALL if self.contour[k] == s}
            candidates[s] = capturable - reachable(BORDER, open_cells - line)
            holes = {k for k in capturable - reachable(BORDER, open_cells) if self.owner[k] == -1}
            excluded[s] = holes - reachable(line, holes)
        common = candidates[0] & candidates[1]
        for s in closing:
            got = candidates[s] - common - excluded[s]
            if self.holder == s:
                self.bonus[s] += sum(self.face[k] for k in got) * 3 // 10
            for k in got:
                self.owner[k] = s
            self.clear(s)

    def clear(self, s):
        for k, mark in enumerate(self.contour):
            if mark == s:
                self.contour[k] = -1

    def substep(self, step, steps):
        living = {s for s in range(2) if self.pos[s] >= 0 and self.death[s] is None}
        moving = {s for s in living if step < steps[s]}
        if not moving:
            return
        dest = self.pos.copy()
        for s in moving:
            dest[s] = NEXT[self.pos[s]].get(self.direction[s], -1)
            if dest[s] < 0 or dest[s] in self.walls:
                self.death[s] = "self_damage"
        living = {s for s in living if self.death[s] is None}
        if len(living) == 2 and (dest[0] == dest[1] or dest == self.pos[::-1]):
            for s in living:
                if self.protected[dest[s]] != s:
                    self.death[s] = "collision"
        living = {s for s in living if self.death[s] is None}
        moving &= living
        for s in moving:
            self.pos[s] = dest[s]
            if self.contour[dest[s]] == s:
                self.death[s] = "self_cut"
        for s in moving:
            opponent = 1 - s
            if opponent in living and self.contour[dest[s]] == opponent:
                self.death[opponent] = "cut"
                self.cut_length[opponent] = self.contour.count(opponent)
        moving = {s for s in moving if self.death[s] is None}
        closing = []
        for s in moving:
            k = self.pos[s]
            if self.state == "on_ground" and k == self.markers[self.zone]:
                self.pickup(s)
                self.new_pickup = True
            if self.owner[k] != s:
                self.contour[k] = s
            elif s in self.contour:
                closing.append(s)
        if closing:
            self.closure(closing)
        for s in living:
            k = self.pos[s]
            if self.death[s] is None and self.owner[k] != s:
                self.contour[k] = s

    def step(self, commands):
        if not self.prepared:
            raise RuntimeError("step requires prepare")
        self.prepared = False
        self.events = []
        self.new_cooldown = self.new_pickup = False
        self.death = [None, None]
        self.cut_length = [0, 0]
        off = [s for s in range(2) if self.restart[s] > 0]
        steps = [0, 0]
        for s, command in enumerate(commands):
            if s in off:
                continue
            if command in OPPOSITE and command != OPPOSITE[self.direction[s]]:
                self.direction[s] = command
            steps[s] = 2 if self.holder == s or self.pos[s] in self.boost else 1
        for i in range(max(steps)):
            self.substep(i, steps)
        for s, cause in enumerate(self.death):
            if cause is None:
                continue
            opponent = 1 - s
            valid_cut = cause == "cut" and opponent not in off and self.death[opponent] is None
            if valid_cut:
                factor = 2 if self.score[s] > self.score[opponent] else 1
                amount = factor * min(40, 2 * self.cut_length[s])
                self.bonus[opponent] += amount
                self.event("bounty", seat=opponent, amount=amount)
            if self.holder == s:
                if valid_cut:
                    self.holder = opponent
                    self.event("core_steal", seat=opponent)
                else:
                    self.cooldown("core_dissipate")
            self.pos[s], self.restart[s] = -1, 3
            self.clear(s)
        for s in off:
            self.restart[s] -= 1
            if self.restart[s]:
                continue
            opponent = 1 - s
            if self.pos[opponent] == self.spawn[s]:
                self.death[opponent] = "restart"
                self.pos[opponent], self.restart[opponent] = -1, 3
                self.clear(opponent)
                if self.holder == opponent:
                    self.cooldown("core_dissipate")
            self.pos[s] = self.spawn[s]
            self.direction[s] = ("U", "D")[s]
        if self.holder >= 0 and not self.new_pickup:
            self.hold_left -= 1
            if self.hold_left == 0:
                self.cooldown("core_overload")
        if self.state in ("cooldown", "forecast") and not self.new_cooldown:
            self.respawn_in -= 1
        self.score = self.bonus.copy()
        for k, s in enumerate(self.owner):
            if s >= 0:
                self.score[s] += self.face[k]
        if self.score[0] != self.score[1]:
            self.lead[int(self.score[1] > self.score[0])] += 1
