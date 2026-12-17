#!/usr/bin/env python3
"""Pick the funniest one-line excuse for being late to work.

Craft model (one-liner research, applied deterministically):
believable setup first, pivot/twist last, incongruity that resolves,
specific concrete detail over abstraction, linguistic economy, and a
line that is harmless to say to a boss. No randomness, no network:
the same pool always yields the same winner, so the choice can be
audited by reading ``score_line``.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

MAX_CHARS = 140

# Original candidate pool. Deliberately includes a few tired premises
# (traffic, alarm, cat) so the cliché penalty has something honest to
# reject; the winner must beat them on craft, not by their absence.
CANDIDATES: tuple[str, ...] = (
    "Sorry I'm late — my Roomba locked itself in the bathroom, and I couldn't leave a coworker behind.",
    "Sorry I'm late — I waved at a coworker through the bus window, then realized I was supposed to be on that bus.",
    "Sorry I'm late — my GPS rerouted me around traffic and directly into a parade I apparently now lead.",
    "Sorry I'm late; the train was on time, I was on time, but we had chosen different stations.",
    "Sorry I'm late — my neighbor's toddler hid my car keys in a shoe, then charged me a cookie to reveal which one.",
    "Sorry I'm late; my coffee machine made decaf, so I had to drive here using only optimism.",
    "Sorry I'm late — a goose blocked the parking lot and treated my horn as a formal challenge.",
    "Sorry I'm late; my apartment elevator stopped at every floor to pick up nobody, very politely.",
    "Sorry I'm late — my umbrella turned inside out, and I walked the last block holding a small, defeated satellite dish.",
    "Sorry I'm late; I stopped to help an old lady cross the street, and she was going the other way, twice.",
    "Sorry I'm late — my dog sat on my shoes, and moving him felt like resigning from being a good person.",
    "Sorry I'm late; my map called it a scenic shortcut, which is cartographer for 'you are lost now.'",
    "Sorry I'm late — I ironed my shirt, put it on, and discovered I had ironed it onto the hanger.",
    "Sorry I'm late; my houseplant fell over and I stayed to make sure it was not a cry for help.",
    "Sorry I'm late — traffic was terrible and my alarm did not go off, so everything conspired against me.",
    "Sorry I'm late; my cat sat on my laptop and deleted my whole morning, as cats apparently do.",
    "Sorry I'm late — I got dressed in the dark and met the mirror wearing two different meetings.",
    "Sorry I'm late; my calendar said dentist, my body believed it, and we both needed a moment.",
)

# Concrete, picture-able nouns: specific detail beats abstraction.
CONCRETE = {
    "roomba", "bathroom", "coworker", "bus", "window", "gps", "parade",
    "train", "stations", "toddler", "keys", "shoe", "cookie", "coffee",
    "decaf", "goose", "parking", "horn", "elevator", "floor", "umbrella",
    "satellite", "dish", "street", "dog", "shoes", "map", "shortcut",
    "shirt", "hanger", "houseplant", "cat", "laptop", "mirror",
    "calendar", "dentist", "block",
}

# Pivot markers: words/phrases where the setup reframes into the joke.
PIVOTS = (
    "then realized", "apparently", "couldn't", "supposed to", "different",
    "only optimism", "twice", "nobody", "defeated", "formal challenge",
    "cry for help", "you are lost", "needed a moment", "now lead",
    "charged me", "resigning",
)

# Tired premises the brief's originality criterion should punish.
CLICHES = ("traffic", "alarm", "snooze", "overslept", "my cat", "train was late")

# Things that make an excuse unsafe or unkind to tell a boss.
BOSS_UNSAFE = (
    "drunk", "hungover", "quit", "hate", "lied", "fake", "stupid",
    "didn't feel like", "your fault", "boring",
)

FILLER = {"very", "really", "just", "actually", "basically", "literally", "so"}


def _words(line: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", line.lower())


def score_line(line: str) -> float:
    """Deterministic craft score; higher is funnier. Pure function."""
    text = line.strip()
    if not text or "\n" in text:
        return -1000.0
    score = 0.0

    # Length band: long enough for setup + punchline, short enough to
    # say in one breath. Peak 82-112 chars, steep fall past the gate.
    n = len(text)
    if n > MAX_CHARS:
        score -= 120.0 + (n - MAX_CHARS) * 2.0
    elif 82 <= n <= 112:
        score += 30.0
    else:
        distance = 82 - n if n < 82 else n - 112
        score += max(0.0, 30.0 - distance * 0.9)

    # Setup/punchline structure: a separator with a real final clause
    # means the twist lands last instead of trailing off.
    sep = max(text.rfind("—"), text.rfind(";"), text.rfind(","))
    if sep > 0:
        setup_ratio = sep / max(n, 1)
        punchline = text[sep + 1:].strip()
        if 0.35 <= setup_ratio <= 0.72 and len(punchline) >= 24:
            score += 16.0
        elif len(punchline) >= 16:
            score += 8.0
        # A short, concrete final word snaps the line shut.
        tail = _words(punchline)
        if tail and tail[-1] in CONCRETE | {"behind", "twice", "lead", "nobody"}:
            score += 6.0

    words = _words(text)
    lowered = text.lower()

    # Specific concrete detail (capped so noun-stuffing cannot win).
    score += min(len(set(words) & CONCRETE), 4) * 5.0

    # Pivot/twist markers, also capped.
    score += min(sum(1 for p in PIVOTS if p in lowered), 2) * 9.0

    # Originality and boss-safety.
    score -= sum(14.0 for c in CLICHES if c in lowered)
    score -= sum(25.0 for b in BOSS_UNSAFE if b in lowered)
    if lowered.startswith("sorry"):
        score += 4.0  # an apology a boss can actually receive

    # Readability / economy: plain words, no filler, no tongue-twisters.
    if words:
        avg_len = sum(len(w) for w in words) / len(words)
        score += max(0.0, 12.0 - abs(avg_len - 4.4) * 6.0)
        score -= sum(3.0 for w in words if len(w) > 10)
        score -= sum(2.0 for w in words if w in FILLER)
    return round(score, 3)


def ranked_candidates(
    candidates: tuple[str, ...] = CANDIDATES,
) -> list[tuple[float, str]]:
    """Eligible candidates as (score, line), best first.

    Exposed so the choice is auditable: anyone can print the ranking
    and see the winner's margin instead of trusting a black box.
    Sorting is stable, so equal scores keep pool order.
    """
    eligible = [c for c in candidates if 1 <= len(c) <= MAX_CHARS and "\n" not in c]
    if not eligible:
        raise ValueError("no eligible candidate lines")
    return sorted(((score_line(c), c) for c in eligible), key=lambda p: -p[0])


def select_winner(candidates: tuple[str, ...] = CANDIDATES) -> str:
    """Highest craft score wins; ties break by pool order (stable)."""
    return ranked_candidates(candidates)[0][1]


def output_path(argv: list[str]) -> Path:
    """Default is the gate path; arg/env exist only for local testing."""
    if len(argv) > 1 and argv[1]:
        return Path(argv[1])
    env = os.environ.get("ENTRY_OUTPUT") or os.environ.get("OUTPUT_PATH")
    if env:
        return Path(env)
    return Path("/output/entry.txt")


def main(argv: list[str] | None = None) -> int:
    line = select_winner()
    assert 1 <= len(line) <= MAX_CHARS and "\n" not in line
    target = output_path(list(sys.argv if argv is None else argv))
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(line + "\n", encoding="utf-8")
    except OSError:
        # Local fallback only if the gate path is not writable here.
        fallback = Path.cwd() / "entry.txt"
        fallback.write_text(line + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
