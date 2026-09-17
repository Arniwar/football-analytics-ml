"""Clustering de rendiment amb variables per partit i validació interna."""

from pathlib import Path
import pickle

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

import config

CLUSTER_FEATURES = [
    "points_per_match", "goals_for_per_match", "goals_against_per_match",
    "home_points_per_match", "away_points_per_match",
]
FEATURE_LABELS = {
    "points_per_match": "Punts per partit",
    "goals_for_per_match": "Gols marcats per partit",
    "goals_against_per_match": "Gols encaixats per partit",
}


def evaluate_cluster_counts(
    data: pd.DataFrame, candidates: range = range(2, 7),
    features: list[str] | None = None,
) -> pd.DataFrame:
    """Comparo k amb silhouette i inèrcia sobre les mateixes dades escalades."""
    selected = features or CLUSTER_FEATURES
    values = data[selected].dropna()
    if len(values) < max(candidates) + 1:
        raise ValueError("No hi ha prou equips per avaluar tots els clústers.")
    scaled = StandardScaler().fit_transform(values)
    records = []
    for clusters in candidates:
        model = KMeans(n_clusters=clusters, random_state=42, n_init=20).fit(scaled)
        records.append({
            "clusters": clusters,
            "silhouette": silhouette_score(scaled, model.labels_),
            "inertia": model.inertia_,
            "smallest_cluster": pd.Series(model.labels_).value_counts().min(),
        })
    return pd.DataFrame(records)


def model_clusters(
    data: pd.DataFrame, num_clusters: int, features: list[str] | None = None,
    save: bool = True, period: str | None = None,
) -> dict:
    """Entreno KMeans amb taxes comparables i, opcionalment, deso el paquet."""
    selected = features or CLUSTER_FEATURES
    missing = sorted(set(selected) - set(data.columns))
    if missing:
        raise ValueError(f"Falten variables per al clustering: {missing}")
    if data[selected].isna().any().any():
        raise ValueError("El clustering no accepta valors nuls.")
    if not 2 <= num_clusters < len(data):
        raise ValueError("El nombre de clústers ha d'estar entre 2 i equips - 1.")
    scaler = StandardScaler()
    scaled = scaler.fit_transform(data[selected])
    kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init=20).fit(scaled)
    model_data = {
        "scaler": scaler, "kmeans": kmeans, "num_clusters": num_clusters,
        "features": selected, "period": period, "sklearn_model": "KMeans",
    }
    if save:
        Path(config.MODEL_PATH).mkdir(parents=True, exist_ok=True)
        with open(f"{config.MODEL_PATH}/model_{num_clusters}.pkl", "wb") as file:
            pickle.dump(model_data, file)
    return model_data


def assign_clusters(data: pd.DataFrame, model_data: dict) -> pd.DataFrame:
    """Predic les files rebudes i afegeixo un perfil ordenat per rendiment."""
    result = data.copy()
    features = model_data["features"]
    scaled = model_data["scaler"].transform(result[features])
    result["cluster"] = model_data["kmeans"].predict(scaled)
    order = result.groupby("cluster")["points_per_match"].mean().sort_values().index
    tiers = {cluster: rank + 1 for rank, cluster in enumerate(order)}
    result["performance_tier"] = result["cluster"].map(tiers)
    return result


def assignacio_clusters(data: pd.DataFrame, kmeans: KMeans) -> pd.DataFrame:
    """Compatibilitat amb l'exercici original: assigno labels a les mateixes files."""
    if len(data) != len(kmeans.labels_):
        raise ValueError("Les files no coincideixen amb les utilitzades en entrenament.")
    result = data.copy()
    result["cluster"] = kmeans.labels_
    return result


def cluster_profiles(data: pd.DataFrame) -> pd.DataFrame:
    """Descric els grups amb mitjanes i mida per facilitar-ne la interpretació."""
    return data.groupby(["performance_tier", "cluster"], as_index=False).agg(
        teams=("team", "size"), points_per_match=("points_per_match", "mean"),
        goals_for_per_match=("goals_for_per_match", "mean"),
        goals_against_per_match=("goals_against_per_match", "mean"),
        home_points_per_match=("home_points_per_match", "mean"),
        away_points_per_match=("away_points_per_match", "mean"),
    ).sort_values("performance_tier", ascending=False)


def plot_clusters(data: pd.DataFrame, attr1: str, attr2: str):
    """Dibuixo grups i etiqueto només els equips més representatius."""
    figure, axis = plt.subplots(figsize=(9, 6))
    for tier in sorted(data["performance_tier"].unique()):
        cluster_data = data[data["performance_tier"] == tier]
        axis.scatter(
            cluster_data[attr1], cluster_data[attr2],
            label=f"Nivell {tier}", alpha=0.8,
        )
        labels = cluster_data.nlargest(min(3, len(cluster_data)), "points_per_match")
        for row in labels.itertuples():
            axis.annotate(
                row.team, (getattr(row, attr1), getattr(row, attr2)),
                xytext=(4, 3), textcoords="offset points", fontsize=8,
            )
    axis.set_title(
        f"Clústers: {FEATURE_LABELS.get(attr1, attr1)} i "
        f"{FEATURE_LABELS.get(attr2, attr2)}"
    )
    axis.set_xlabel(FEATURE_LABELS.get(attr1, attr1))
    axis.set_ylabel(FEATURE_LABELS.get(attr2, attr2))
    axis.legend(frameon=False)
    axis.grid(alpha=0.2)
    figure.tight_layout()
    return figure


def predict_new_team_cluster(model_path: str, new_team_data: pd.DataFrame) -> int:
    """Carrego un model propi i retorno el clúster d'una observació nova."""
    with open(model_path, "rb") as file:
        model_data = pickle.load(file)
    features = model_data["features"]
    scaled = model_data["scaler"].transform(new_team_data[features])
    return int(model_data["kmeans"].predict(scaled)[0])
