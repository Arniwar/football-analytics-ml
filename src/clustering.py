"""Clustering de rendiment amb variables per partit i validació interna."""

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

CLUSTER_FEATURES = [
    "points_per_match", "goals_for_per_match", "goals_against_per_match",
    "home_points_per_match", "away_points_per_match",
]


def _validated_features(
    data: pd.DataFrame, selected: list[str], candidates: range | list[int],
) -> pd.DataFrame:
    """Faig servir les mateixes files per avaluar i entrenar."""
    missing = sorted(set(selected) - set(data.columns))
    if missing:
        raise ValueError(f"Falten variables per al clustering: {missing}")
    values = data[selected]
    if values.isna().any().any():
        raise ValueError("El clustering no accepta valors nuls.")
    if not candidates or min(candidates) < 2 or max(candidates) >= len(values):
        raise ValueError("El nombre de clústers ha d'estar entre 2 i equips - 1.")
    if len(values.drop_duplicates()) < max(candidates):
        raise ValueError("No hi ha prou perfils diferents per als clústers sol·licitats.")
    return values


def fit_kmeans(scaled, clusters: int, seed: int = 42) -> KMeans:
    """Comparo i ajusto amb la mateixa configuració."""
    return KMeans(n_clusters=clusters, random_state=seed, n_init=20).fit(scaled)


def evaluate_cluster_counts(
    data: pd.DataFrame, candidates: range = range(2, 7),
    features: list[str] | None = None,
) -> pd.DataFrame:
    """Comparo k amb silhouette i inèrcia sobre les mateixes dades escalades."""
    selected = features or CLUSTER_FEATURES
    values = _validated_features(data, selected, candidates)
    scaled = StandardScaler().fit_transform(values)
    records = []
    for clusters in candidates:
        model = fit_kmeans(scaled, clusters)
        records.append({
            "clusters": clusters,
            "silhouette": silhouette_score(scaled, model.labels_),
            "inertia": model.inertia_,
            "smallest_cluster": pd.Series(model.labels_).value_counts().min(),
        })
    return pd.DataFrame(records)


def model_clusters(
    data: pd.DataFrame, num_clusters: int, features: list[str] | None = None,
    period: str | None = None,
) -> dict:
    """Entreno KMeans amb taxes comparables en memòria."""
    selected = features or CLUSTER_FEATURES
    values = _validated_features(data, selected, [num_clusters])
    if "points_per_match" not in data or data["points_per_match"].isna().any():
        raise ValueError("Calen punts per partit per ordenar els nivells.")
    scaler = StandardScaler()
    scaled = scaler.fit_transform(values)
    kmeans = fit_kmeans(scaled, num_clusters)
    # L'ordre pertany a l'entrenament, fins i tot si després arriba un sol equip.
    means = data["points_per_match"].groupby(kmeans.labels_).mean().sort_values(kind="stable")
    tiers = {int(label): rank for rank, label in enumerate(means.index, start=1)}
    model_data = {
        "tiers": tiers, "scaler": scaler, "kmeans": kmeans, "num_clusters": num_clusters,
        "features": selected, "period": period, "sklearn_model": "KMeans",
    }
    return model_data


def assign_clusters(data: pd.DataFrame, model_data: dict) -> pd.DataFrame:
    """Predic les files rebudes i afegeixo un perfil ordenat per rendiment."""
    result = data.copy()
    features = model_data["features"]
    scaled = model_data["scaler"].transform(result[features])
    result["cluster"] = model_data["kmeans"].predict(scaled)
    result["performance_tier"] = result["cluster"].map(model_data["tiers"])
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
