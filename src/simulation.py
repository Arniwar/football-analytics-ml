"""Reproducible fictional football league. No external files or training data."""

from datetime import date, timedelta

import numpy as np
import pandas as pd

from data_validation import MATCH_COLUMNS, prepare_matches

CORE = ("Núvol Blau", "Foc Polar", "Vall Lunar", "Cims de Corall", "Onada Daurada",
        "Bosc Astral", "Riu de Gel", "Sol de Vidre", "Mar de Coure", "Vent Vermell",
        "Lluna Verda", "Pedra de Llum")
ROTATION = ("Port Estel", "Serra Blava", "Bosc de Sal", "Vall del Tro", "Far de Neu",
            "Roca Solar", "Llac de Foc", "Riu de Plata")
GUESTS = tuple(f"Òrbita {i:02}" for i in range(1, 22))
CLUBS = CORE + ROTATION + GUESTS


def schedule(teams):
    """Circle method with reversed venues for the second half."""
    ring = list(teams)
    rounds = []
    for day in range(len(ring) - 1):
        pairs = list(zip(ring[:8], reversed(ring[8:])))
        rounds.append([(b, a) if (day if i == 0 else i) % 2 else (a, b)
                       for i, (a, b) in enumerate(pairs)])
        ring = [ring[0], ring[-1], *ring[1:-1]]
    return rounds + [[(b, a) for a, b in pairs] for pairs in rounds]


def score(gap, bonus, rng):
    """Sample goals independently given relative form and home advantage."""
    home, away = rng.poisson([1.2 * np.exp(gap + bonus), 1.2 * np.exp(-gap)])
    return home, away, "H" if home > away else "A" if home < away else "D"


def season_rows(index, strength, rng):
    """Rotate three clubs and invite one newcomer each season."""
    year = 2030 + index
    season = f"{year}-{(year + 1) % 100:02}"
    clubs = [*CORE, *(ROTATION[(index + i) % 8] for i in range(3)), GUESTS[index]]
    rng.shuffle(clubs)
    form = {club: strength[club] + rng.normal(0, 0.13) for club in clubs}
    bonus = 0.30 - 0.012 * index
    for day, pairs in enumerate(schedule(clubs)[:6 if index == 20 else 30]):
        played = date(year, 9, 1) + timedelta(weeks=day)
        for home, away in pairs:
            yield (season, played.strftime("%d-%m-%Y"), home, away,
                   *score(form[home] - form[away], bonus, rng))


def simulate(seed=7301):
    """Simulate 20 full seasons and six rounds of a new season."""
    rng = np.random.default_rng(seed)
    strength = dict(zip(CLUBS, rng.normal(0, 0.21, len(CLUBS))))
    records = [row for i in range(len(GUESTS)) for row in season_rows(i, strength, rng)]
    return prepare_matches(pd.DataFrame(records, columns=MATCH_COLUMNS))


def export_csv(matches):
    """Keep provenance in each exported record even if the file is renamed."""
    return matches.assign(source="SYNTHETIC").to_csv(
        index=False, date_format="%d-%m-%Y"
    ).encode("utf-8")
