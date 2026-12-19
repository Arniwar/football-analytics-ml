"""Validació de resultats simulats i cobertura de la lliga de demostració."""

import pandas as pd

MATCH_COLUMNS = ["Season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]


def validate_results(data: pd.DataFrame) -> None:
    """Rebutjo resultats absents o diferents de H, A i D."""
    if "FTR" not in data or not data["FTR"].isin(["H", "A", "D"]).all():
        raise ValueError("FTR ha de contenir només H, A o D, sense nuls.")


def _normalize_seasons(values: pd.Series, dates: pd.Series) -> pd.Series:
    """Valido els anys i normalitzo els dos formats de temporada del CSV."""
    seasons = values.astype("string").str.extract(r"^(\d{4})-(\d{2}|\d{4})$")
    if seasons.isna().any().any():
        raise ValueError("Season ha de tenir format YYYY-YY o YYYY-YYYY.")
    start = seasons[0].astype(int)
    end = seasons[1].astype(int)
    valid_end = end.eq(start + 1) | (seasons[1].str.len().eq(2) & end.eq((start + 1) % 100))
    if (start.lt(2030) | ~valid_end).any():
        raise ValueError("Temporada de simulació invàlida.")
    year = dates.dt.year
    if (~(year.eq(start) | year.eq(start + 1))).any():
        raise ValueError("Hi ha dates fora dels anys de la temporada indicada.")
    return start.astype(str) + "-" + ((start + 1) % 100).astype(str).str.zfill(2)


def prepare_matches(data: pd.DataFrame) -> pd.DataFrame:
    """Normalitzo una còpia i valido el resultat final, sense imputar dades."""
    missing = sorted(set(MATCH_COLUMNS) - set(data.columns))
    if missing:
        raise ValueError(f"Falten columnes obligatòries: {missing}")
    result = data[MATCH_COLUMNS].copy()
    if result.empty or result.isna().any().any():
        raise ValueError("El dataset és buit o conté nuls en columnes obligatòries.")
    for column in ["HomeTeam", "AwayTeam"]:
        if not result[column].map(lambda value: isinstance(value, str)).all():
            raise ValueError(f"{column} ha de contenir noms de text.")
        result[column] = result[column].str.strip()
        if result[column].eq("").any():
            raise ValueError(f"{column} conté noms buits.")
    for column in ["FTHG", "FTAG"]:
        goals = pd.to_numeric(result[column], errors="coerce")
        if (goals.isna() | goals.lt(0) | goals.mod(1).ne(0)).any():
            raise ValueError(f"{column} ha de contenir gols enters no negatius.")
        result[column] = goals.astype("int64")
    result["Date"] = pd.to_datetime(result["Date"], format="%d-%m-%Y", errors="coerce")
    if result["Date"].isna().any():
        raise ValueError("Date conté dates invàlides; format esperat DD-MM-YYYY.")
    result["Season"] = _normalize_seasons(result["Season"], result["Date"])
    if result["HomeTeam"].eq(result["AwayTeam"]).any():
        raise ValueError("Un equip no pot jugar contra si mateix.")
    if result.duplicated(["Season", "HomeTeam", "AwayTeam"]).any():
        raise ValueError("Hi ha partits duplicats per temporada, local i visitant.")
    validate_results(result)
    expected = pd.Series("D", index=result.index)
    expected.loc[result["FTHG"] > result["FTAG"]] = "H"
    expected.loc[result["FTHG"] < result["FTAG"]] = "A"
    if result["FTR"].ne(expected).any():
        raise ValueError("FTR no coincideix amb els gols del partit.")
    return result


def season_coverage(data: pd.DataFrame) -> pd.DataFrame:
    """Comprovo el calendari de doble volta sobre partits ja validats."""
    records = []
    for season, matches in data.groupby("Season", sort=True):
        expected_teams = 16
        teams = set(matches["HomeTeam"]) | set(matches["AwayTeam"])
        expected_matches = expected_teams * (expected_teams - 1)
        if len(teams) > expected_teams or len(matches) > expected_matches:
            raise ValueError(f"La temporada {season} supera el calendari esperat.")
        records.append({
            "season": season, "teams": len(teams), "matches": len(matches),
            "expected_matches": expected_matches,
            "complete": len(teams) == expected_teams and len(matches) == expected_matches,
        })
    return pd.DataFrame(records, columns=[
        "season", "teams", "matches", "expected_matches", "complete",
    ])


def available_seasons(coverage: pd.DataFrame, include_incomplete: bool = False) -> list[str]:
    """Aplico el mateix criteri de cobertura a la consola i al dashboard."""
    return coverage.loc[coverage["complete"] | include_incomplete, "season"].tolist()


def select_analysis_period(data: pd.DataFrame, include_incomplete: bool = False) -> pd.DataFrame:
    """Selecciono temporades completes per defecte; retorno una còpia."""
    seasons = available_seasons(season_coverage(data), include_incomplete)
    selected = data.loc[data["Season"].isin(seasons)].copy()
    if selected.empty:
        raise ValueError("No hi ha partits per al període seleccionat.")
    return selected
