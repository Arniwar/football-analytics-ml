# Football analytics · Can we detect a change in home advantage?

[Versió en català](README.ca.md) · [Clustering dashboard](screenshots/clustering.png) · [Mobile preview](screenshots/mobile.png)

**4,800 simulated matches · 40 fictional clubs · 20 complete seasons · 1,000 KMeans fits**

I built a Streamlit dashboard to test whether an analysis pipeline can recover a trend deliberately built into a football simulation. The home win rate fell from **45.54% to 43.33%** across two ten-season windows. The underlying home scoring bonus declines by design.

This public edition adapts my historical LaLiga coursework. **All fixtures, results and model inputs in the demo are synthetic.** The repository name reflects the original project. These figures describe a fictional league and cannot establish trends in real football.

![Synthetic league overview with a season filter, home win rates and team rankings](screenshots/dashboard.png)

## Explore the dashboard

- **Resum** shows home wins per season and the match-weighted rate for each decade. Select a single season to see the breakdown of home wins, draws and away wins.
- **Equips** and **Duels** compare up to six teams or examine individual fixtures between two clubs.
- **Patrons** lets you filter out small samples. The top-ranked club played only 30 matches, compared with up to 600 for permanent clubs.
- **Clústers** refits KMeans for the selected period. **Dades** exports filtered fixtures with `source=SYNTHETIC` on every row.

## Run locally

Use Python 3.11 and PowerShell. A shallow clone retrieves the current demo without the older academic commits. No API key, match file or saved model is required. The dashboard is in Catalan.

```powershell
git clone --depth 1 https://github.com/Arniwar/Historical-analysis-of-LaLiga-1995-2025.git football-demo
cd football-demo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run src/app.py --server.address=127.0.0.1
```

## How the experiment works

1. **Generate.** The [simulator](src/simulation.py) uses seed 7301. Each season has 16 clubs, playing every opponent home and away. Twelve clubs stay, three rotate and one guest joins each season. Goals follow Poisson distributions with club strength, seasonal variation and a declining home bonus on the log scale.
2. **Validate.** [Fixture checks](src/data_validation.py) cover dates, duplicates, goals and outcome consistency. The default analysis excludes 48 fixtures from the partially simulated 2050–51 season.
3. **Measure.** [Team metrics](src/analytics.py) award 3 points for a win and 1 for a draw. Home teams won 1,093 of 2,400 matches in 2030–31 through 2039–40 and 1,040 of 2,400 in 2040–41 through 2049–50. The difference is **−2.21 percentage points** before rounding the rates.
4. **Compare.** The [clustering pipeline](src/clustering.py) standardises points, goals scored, goals conceded, home points and away points per game. Four configurations × five values of k × 50 seeds measure sensitivity to features, sample size and initialisation. In the baseline, k = 3 achieved a mean silhouette of 0.567 and all 50 fits agreed. For k = 6, 36 matched seed 42. Agreement measures stability, not predictive accuracy.

## Reproduce the study

Stop Streamlit with Ctrl+C. Tests regenerate the simulation and compare all 20 model summaries with the [fixed stability table](src/synthetic_stability.json). The last command rewrites that table for the complete simulated seasons. The dashboard reads it independently of the active filter.

```powershell
python -m pytest tests -q
python -m pylint src tests
python src/study.py
```

**Arnau Guerra González** · AI & Big Data · [MIT licence for the code](LICENSE). Earlier academic commits contain third-party material with separate rights. This demo neither reads nor redistributes those files in its current tree.
