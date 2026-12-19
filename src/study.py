"""Stability study on simulated seasons only."""

from pathlib import Path
from collections import Counter
from itertools import combinations
from math import comb

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from analytics import team_period_summary
from data_validation import select_analysis_period
from simulation import simulate
from clustering import CLUSTER_FEATURES, fit_kmeans

REFERENCE = 42
SEEDS = range(50)
SCENARIOS = {
    "baseline": (CLUSTER_FEATURES, 0),
    "without_total_ppg": (CLUSTER_FEATURES[1:], 0),
    "ppg_and_gap": (CLUSTER_FEATURES[:3] + ["home_advantage_ppg"], 0),
    "min_100": (CLUSTER_FEATURES, 100),
}


def home_rates(matches: pd.DataFrame, seasons_per_block: int = 10) -> pd.DataFrame:
    """Agrupo per temporada inicial i dono el mateix pes a cada partit."""
    if matches.empty or seasons_per_block < 1:
        raise ValueError("Calen partits i una mida de bloc positiva.")
    years = matches["Season"].str[:4].astype(int)
    block = (years - years.min()) // seasons_per_block
    summary = matches.assign(home_win=matches["FTR"].eq("H")).groupby(block).agg(
        first=("Season", "min"), last=("Season", "max"), seasons=("Season", "nunique"),
        matches=("FTR", "size"), home_wins=("home_win", "sum"),
    ).reset_index(drop=True)
    summary["home_win_rate"] = summary["home_wins"] / summary["matches"]
    return summary


def mean_pairwise_ari(labels: list[np.ndarray]) -> float:
    """Comparo totes les parelles de llavors sense privilegiar la de referència."""
    if len(labels) < 2:
        raise ValueError("Calen almenys dues particions.")
    # Les etiquetes poden canviar de número. Codifico per ordre de primera aparició.
    counts = Counter(tuple(pd.factorize(row)[0]) for row in labels)
    total = sum(comb(n, 2) for n in counts.values())
    for (a, count_a), (b, count_b) in combinations(counts.items(), 2):
        total += count_a * count_b * adjusted_rand_score(a, b)
    return total / comb(len(labels), 2)


def seed_trials(scaled, k: int, seeds: range) -> tuple[pd.DataFrame, dict, np.ndarray]:
    """Mesuro la qualitat i l'estabilitat amb el mateix ordre d'equips."""
    if REFERENCE not in seeds or len(seeds) < 2:
        raise ValueError("Calen dues llavors com a mínim, inclosa la 42.")
    if not 2 <= k < len(scaled) or len(np.unique(scaled, axis=0)) < k:
        raise ValueError("No hi ha prou equips o perfils diferents per a aquest k.")
    models = {seed: fit_kmeans(scaled, k, seed) for seed in seeds}
    reference = models[REFERENCE].labels_
    rows = []
    for seed, model in models.items():
        labels = model.labels_
        rows.append({
            "seed": seed, "silhouette": silhouette_score(scaled, labels),
            "inertia": model.inertia_, "ari_vs_42": adjusted_rand_score(reference, labels),
            "sizes": "/".join(map(str, sorted(np.bincount(labels)))),
        })
    trials = pd.DataFrame(rows)
    baseline = trials.loc[trials.seed == REFERENCE].iloc[0]
    summary = {
        "silhouette_42": baseline.silhouette, "sizes_42": baseline.sizes,
        "silhouette_mean": trials.silhouette.mean(),
        "silhouette_min": trials.silhouette.min(), "silhouette_max": trials.silhouette.max(),
        "same_as_42": int(trials.ari_vs_42.eq(1).sum()), "runs": len(trials),
        "pairwise_ari": mean_pairwise_ari([model.labels_ for model in models.values()]),
    }
    return trials, summary, reference


def compare_models(teams: pd.DataFrame, seeds=SEEDS, candidates=range(2, 7)):
    """Canvio una decisió cada vegada i torno a escalar cada mostra."""
    details, summaries, partitions = [], [], {}
    teams = teams.set_index("team", verify_integrity=True)
    with threadpool_limits(limits=1):
        for name, (features, minimum) in SCENARIOS.items():
            sample = teams.loc[teams.matches >= minimum, features]
            if sample.empty or sample.isna().any().any():
                raise ValueError(f"Mostra buida o incompleta a {name}.")
            scaled = StandardScaler().fit_transform(sample)
            for k in candidates:
                trials, summary, labels = seed_trials(scaled, k, seeds)
                partitions[name, k] = pd.Series(labels, index=sample.index)
                details.append(trials.assign(scenario=name, teams=len(sample), k=k))
                summaries.append({"scenario": name, "teams": len(sample), "k": k, **summary})
    return _comparison_tables(details, summaries, partitions)


def _comparison_tables(details, summaries, partitions):
    """Comparo la mateixa llista de clubs fins i tot si canvia el llindar."""
    for row in summaries:
        labels = partitions[row["scenario"], row["k"]]
        baseline = partitions["baseline", row["k"]].loc[labels.index]
        row["ari_vs_baseline"] = adjusted_rand_score(baseline, labels)
    assignments = pd.concat(partitions, names=["scenario", "k", "team"]).rename("cluster_42")
    return pd.concat(details, ignore_index=True), pd.DataFrame(summaries), assignments.reset_index()


def build_reference():
    """Compute stability scores exclusively on simulated complete seasons."""
    teams = team_period_summary(select_analysis_period(simulate()))
    return compare_models(teams)[1]


if __name__ == "__main__":
    build_reference().to_json(Path(__file__).with_name("synthetic_stability.json"),
                              orient="records", indent=2, double_precision=8)
