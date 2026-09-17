# Anàlisi històrica de LaLiga (1995–2025)

Projecte acadèmic d'IA i Big Data que estudia 30 temporades completes de
Primera Divisió amb Python, pandas, Matplotlib i scikit-learn. Inclou validació
del dataset, anàlisi descriptiva, evolució temporal, comparació d'equips,
clustering KMeans i una interfície Streamlit.

## Abast i dades

El fitxer original `src/data/LaLiga_Matches.csv` es conserva sense canvis. Té
11.664 partits des de 1995-96 fins a la jornada 10 de 2025-26. L'anàlisi
principal utilitza 11.564 partits de les 30 temporades completes, de 1995-96 a
2024-25. La temporada 2025-26 només s'inclou mitjançant una opció explícita.

La càrrega valida les columnes obligatòries, dates, gols, resultats, duplicats i
coherència entre marcador i FTR. També normalitza `Villareal` a `Villarreal`,
de manera que el conjunt conté 47 equips diferents. No s'imputen marcadors i
una temporada en què un equip no participa no es converteix en una temporada
amb zero punts.

La descripció detallada de variables, decisions i limitacions és a
[`docs/ANALYSIS.md`](docs/ANALYSIS.md). El model de clustering està documentat a
[`docs/MODEL_CARD.md`](docs/MODEL_CARD.md).

## Preguntes d'anàlisi

El projecte respon a preguntes adequades a les variables disponibles:

- Com han evolucionat els gols i l'avantatge local per temporada?
- Quins equips tenen millor rendiment per partit, no només més acumulació?
- Quins perfils ofensius i defensius apareixen?
- Quins equips depenen més de jugar a casa?
- Quina regularitat han mantingut els equips entre les temporades disputades?
- Es poden agrupar els equips en perfils de rendiment comparables?

Els principals resultats del període complet són:

- Barcelona lidera els punts per partit (2,144), seguit de Real Madrid (2,118).
- La temporada amb més gols per partit és 2016-17 (2,942); la més baixa,
  2005-06 (2,463).
- Les victòries locals oscil·len entre el 41,6 % de 2020-21 i el 52,4 % de
  2000-01.
- Amb un mínim de 100 partits, Numancia presenta la diferència més gran entre
  punts per partit a casa i fora (1,026). És descriptiu i no demostra causalitat.
- El model de quatre grups situa Barcelona i Real Madrid en el nivell superior.
  Tot i això, `k=2` obté el silhouette més alt (0,478); es conserva `k=4` per
  comparar-lo amb l'exercici acadèmic original.

## Instal·lació

Requereix Python 3.10 o posterior. Des de l'arrel del repositori:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Les versions admeses estan acotades per versió major a `requirements.txt`.
Els models serialitzats amb pickle només s'han de carregar des d'aquest projecte
i amb un entorn compatible.

## Execució

Anàlisi complet per consola, amb figures i models:

```powershell
python src/main.py
```

Per incloure també la temporada parcial 2025-26:

```powershell
python src/main.py --include-incomplete
```

Interfície gràfica:

```powershell
python -m streamlit run src/app.py
```

La interfície ofereix un filtre temporal global i sis apartats: resum, equips,
duels directes, patrons, clústers i dades. El filtratge actualitza tots els càlculs de manera
coherent. El model no es reentrena de forma oculta: la pestanya de clústers
indica el període actiu, el nombre de grups i les mètriques de validació.

## Arquitectura

```text
src/
├── app.py                 # Interfície Streamlit
├── main.py                # Execució reproduïble per consola
├── config.py              # Rutes del projecte
├── data_validation.py     # Contracte i cobertura del dataset
├── analytics.py           # Mètriques compartides
├── visualizations.py      # Figures reutilitzables
├── exercises/             # Exercicis originals i clustering revisat
├── data/                  # CSV original
├── img/                   # Figures generades
└── model/                 # Model i escalador serialitzats
tests/                     # Proves unitàries, de regressió i integració
docs/                      # Metodologia i model card
```

El flux és únic: CSV original → validació → selecció temporal → taules
analítiques → visualitzacions i models → consola o interfície. Això evita
duplicar regles de negoci entre `main.py` i Streamlit.

## Clustering

KMeans utilitza cinc taxes estandarditzades:

- punts per partit;
- gols marcats per partit;
- gols encaixats per partit;
- punts per partit a casa;
- punts per partit fora.

S'han eliminat els totals acumulats, la suma redundant de gols i l'aforament de
l'estadi. L'aforament disponible no és una sèrie històrica documentada i no és
adequat per caracteritzar directament trenta temporades de rendiment.

Es comparen de 2 a 6 grups mitjançant silhouette, inèrcia i mida del grup més
petit. Les etiquetes internes de KMeans no tenen ordre; el projecte crea
`performance_tier`, ordenat per la mitjana de punts per partit, només per fer
la interpretació més clara.

## Qualitat i proves

```powershell
python -m pytest tests -q
python -m pylint src tests
```

Les proves cobreixen validació, alias, punts 3-1-0, totals, cobertura temporal,
taxes, absències de temporades, clustering, persistència i les dues execucions
completes. Els artefactes de les proves s'escriuen en carpetes temporals.

La documentació HTML es pot regenerar amb:

```powershell
$env:PYTHONPATH = "src"
python -m pydoc -w main config data_validation analytics visualizations `
  exercises.ex1 exercises.ex2 exercises.ex3 exercises.ex4 exercises.ex5 `
  exercises.ex6 exercises.ex7
Move-Item -Path *.html -Destination doc -Force
```

## Referències aplicades

- [Football-Data — resultats històrics d'Espanya](https://football-data.co.uk/spainm.php),
  com a referència de l'esquema FTHG, FTAG i FTR.
- [Python Football Data Analysis](https://github.com/pillaikartik10/python-football-data-analysis),
  per l'ús de taxes i mínims de partits en comparacions històriques.
- [La Liga 2023/24 Data Insights](https://github.com/jsaintfleur/Machine-Learning-and-Insights-for-La-Liga-2023-24),
  per separar mètriques de local, visitant, atac i defensa.
- [Silhouette analysis de scikit-learn](https://scikit-learn.org/stable/auto_examples/cluster/plot_kmeans_silhouette_analysis.html),
  per comparar nombres de clústers.
- [Persistència de models de scikit-learn](https://scikit-learn.org/stable/model_persistence.html),
  per documentar les limitacions dels fitxers pickle.

No s'ha copiat codi d'aquestes referències. Les idees s'han adaptat a les
preguntes i al volum d'aquest projecte.

## Autoria i llicència

Arnau Guerra González. Codi distribuït sota la llicència MIT inclosa a
[`LICENSE`](LICENSE).
