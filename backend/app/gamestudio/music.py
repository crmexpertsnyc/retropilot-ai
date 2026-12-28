"""Original tunes from a number. The same seed and mood always give the same notes; nothing is taken from another tune.

A tune is two lists of steps: note numbers (1 = C-0, 13 = C-1 ...), 0 = nothing new.
"""

from __future__ import annotations

import random

PAL_HZ, NTSC_HZ = 985248, 1022727
MOODS = {  # scale steps, chord roots (in scale steps), frames per step
    "heroic": ((0, 2, 4, 5, 7, 9, 11), (0, 4, 5, 3), 7),
    "dark": ((0, 2, 3, 5, 7, 8, 10), (0, 5, 3, 4), 7),
    "tense": ((0, 1, 3, 5, 7, 8, 10), (0, 1, 0, 6), 6),
    "calm": ((0, 2, 4, 7, 9, 12, 14), (0, 3, 1, 2), 9),
}


def frequencies(hz: int) -> list[int]:
    """SID values for the notes 1 to 95 (A-4 = 440 Hz is note 58); number 0 is not used."""
    out = [0]
    for note in range(1, 96):
        out.append(min(0xFFFF, round(440 * 2 ** ((note - 58) / 12) * 2**24 / hz)))
    return out


def compose(seed: int, mood: str, bars: int = 8) -> tuple[list[int], list[int], int]:
    """(lead, bass, frames per step). A bar has 16 steps; the first phrase comes back, so it sounds like a tune."""
    scale, roots, tempo = MOODS[mood]
    rng = random.Random(f"retropilot:{seed}:{mood}:{bars}")
    key = 1 + 12 * 3 + rng.randrange(0, 7)

    def pitch(step: int) -> int:
        octave, n = divmod(step, len(scale))
        return key + 12 * octave + scale[n]

    rhythm = [rng.choice([(0, 3, 6, 8, 11, 14), (0, 2, 4, 8, 10, 12), (0, 4, 6, 8, 12, 14), (0, 3, 6, 10, 12)]) for _ in range(2)]
    shape = [[rng.choice((0, 2, 4, 4, 7, 5, 2)) for _ in range(6)] for _ in range(2)]
    lead, bass = [0] * (bars * 16), [0] * (bars * 16)
    for bar in range(bars):
        root, part = roots[bar % 4], bar // 2 % 2 if bar % 4 != 3 else 1
        for n, at in enumerate(rhythm[part]):
            lead[bar * 16 + at] = pitch(root + shape[part][n] + (7 if bars > 4 and bar >= bars // 2 and n < 2 else 0))
        if bar == bars - 1:  # home again
            lead[bar * 16 + 12] = pitch(0)
        for at in range(0, 16, 2):
            low = pitch(root) - 24
            bass[bar * 16 + at] = low + (12 if at % 4 == 2 else 0)
    return lead, bass, tempo
