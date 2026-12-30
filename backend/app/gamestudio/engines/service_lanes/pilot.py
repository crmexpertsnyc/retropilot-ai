"""A simple player for the tests: goes where something is about to be lost, and throws only what is wanted."""

from __future__ import annotations

from ...logic import DOWN, FIRE, UP, Machine

HOME, LATE = 14, 27


def bonus(m: Machine) -> int:
    """A round between two levels: catch what comes, or hit what stands there."""
    y, mem = m.symbols, m.memory
    lane = mem[y["lane"]]
    if mem[y["bonus"]] == 3:
        there = [mem[y["cty"] + 4 * n] for n in range(4)]
        odd = next((n for n in range(4) if there.count(there[n]) == 1), None)
        flying = any(mem[y["ist"] + i] for i in range(12))
        return 0 if odd is None or flying or not any(mem[y["cst"] + i] for i in range(16)) else _to(m, odd)
    if mem[y["bonus"]] == 4:
        return _to(m, mem[y["bseq"] + mem[y["bidx"]]]) if mem[y["bphase"]] == 2 else 0
    things = [(mem[y["ix"] + i], i // 3) for i in range(12) if mem[y["ist"] + i] == 2]
    sent = {i // 3 for i in range(12) if mem[y["ist"] + i] == 1}
    aims = [(mem[y["ctm"] + i], i // 4) for i in range(16) if mem[y["cst"] + i] and i // 4 not in sent]
    if not (what := things or aims):
        return 0
    goal = min(what)[1]
    if goal != lane:
        return DOWN if (goal - lane) % 4 <= 2 else UP
    return FIRE if aims and not things and not m.joystick & FIRE else 0


def _to(m: Machine, goal: int) -> int:
    """To this lane, and then fire."""
    lane = m.memory[m.symbols["lane"]]
    if goal != lane:
        return DOWN if (goal - lane) % 4 <= 2 else UP
    return 0 if m.joystick & FIRE else FIRE


def pilot(m: Machine) -> int:
    y, mem = m.symbols, m.memory
    if mem[y["state"]] == 7:
        return bonus(m)
    if mem[y["state"]] != 2 or mem[y["pdead"]]:
        return 0
    lane, lanes, level = mem[y["lane"]], mem[y["nlanes"]], mem[y["level"]]
    back = (mem[y["lvgtlo"] + level] + 256 * mem[y["lvgthi"] + level]) / 256
    wishes = []  # (pictures left, lane, throw)
    halted = mem[y["hzlane"]] if mem[y["hz"]] == 1 and not mem[y["hzw"]] else -1
    for n in range(lanes):
        if n == halted:
            continue
        steps = min(abs(n - lane), lanes - abs(n - lane)) * 10
        things = [(mem[y["ist"] + 3 * n + i], mem[y["ix"] + 3 * n + i]) for i in range(3)]
        coming = [(x - HOME - 10) / back for s, x in things if s == 2]
        if coming:
            wishes.append((min(coming) - steps - 12, n, False))
        out = sum(s == 1 for s, _ in things)
        for i in sorted(range(4 * n, 4 * n + 4), key=lambda i: mem[y["cx"] + i]):
            if not mem[y["cst"] + i] & 1:
                continue
            need = mem[y["cneed"] + i]
            if out >= need:
                out -= need
                continue
            kind = mem[y["cty"] + i]
            speed = (mem[y["spdlo"] + kind] + 256 * mem[y["spdhi"] + kind]) / 256
            wishes.append(
                ((mem[y["cx"] + i] - LATE) / speed - steps - 60 * need, n, len(coming) + sum(s > 0 for s, _ in things) < 3)
            )
            break
    if not wishes:
        return 0
    soon = min(w for w in wishes)
    # what comes back can't wait; everything else may be done on the way
    if soon[2] is False and soon[0] > 25:
        soon = min((w for w in wishes if w[2]), default=soon)
    _, goal, throw = soon
    if goal != lane:
        return DOWN if (goal - lane) % lanes <= lanes // 2 else UP
    return FIRE if throw and not m.joystick & FIRE else 0
