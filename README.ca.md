# Analítica de futbol · Podem detectar un canvi en l’avantatge local?

[English version](README.md) · [Clústers](screenshots/clustering.png) · [Vista mòbil](screenshots/mobile.png)

**4.800 partits simulats · 40 clubs ficticis · 20 temporades completes · 1.000 ajustos de KMeans**

He creat un tauler amb Streamlit per comprovar si l’anàlisi detecta una tendència introduïda deliberadament al simulador. La taxa de victòries locals baixa del **45,54 % al 43,33 %** entre dos blocs de deu temporades. L’avantatge golejador local disminueix per disseny.

Aquesta versió adapta el meu projecte acadèmic sobre LaLiga, que dona nom al repositori. **Tots els partits, els resultats i les dades del model de la demo són sintètics.** Les xifres descriuen una lliga fictícia i no permeten treure conclusions sobre el futbol real.

![Tauler de la lliga simulada amb victòries locals i classificació](screenshots/dashboard.png)

## Explora el tauler

- **Resum** mostra les victòries locals per temporada i la taxa ponderada per partits de cada dècada. Si selecciones una temporada veuràs el repartiment de victòries i empats.
- **Equips** i **Duels** permeten comparar fins a sis equips o consultar els enfrontaments entre dos clubs.
- **Patrons** permet excloure mostres petites. El líder només ha jugat 30 partits i els clubs permanents n’han jugat 600.
- **Clústers** recalcula KMeans per al període actiu. **Dades** exporta la selecció amb `source=SYNTHETIC` a cada fila.

## Execució local

Utilitza Python 3.11 i PowerShell. La còpia amb profunditat 1 exclou les revisions acadèmiques antigues. No cal cap clau d’API, fitxer de partits ni model desat.

```powershell
git clone --depth 1 https://github.com/Arniwar/Historical-analysis-of-LaLiga-1995-2025.git football-demo
cd football-demo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run src/app.py --server.address=127.0.0.1
```

## Com funciona l’experiment

1. El [simulador](src/simulation.py) utilitza la llavor 7301. Cada temporada té 16 clubs a doble volta. Dotze són permanents, tres roten i un és convidat. Els gols segueixen distribucions de Poisson que depenen de la força de cada equip, la variació estacional i un avantatge local decreixent en escala logarítmica.
2. La [validació](src/data_validation.py) comprova dates, duplicats, gols i resultats. S’exclouen per defecte els 48 partits de la temporada parcial 2050-51.
3. Les [mètriques](src/analytics.py) assignen 3 punts per victòria i 1 per empat. Els locals guanyen 1.093 de 2.400 partits entre 2030-31 i 2039-40 i 1.040 de 2.400 entre 2040-41 i 2049-50. La diferència és de **−2,21 punts percentuals** calculada abans d’arrodonir les taxes.
4. El [model](src/clustering.py) estandarditza punts, gols a favor i en contra, punts a casa i punts a fora per partit. L’estudi compara quatre configuracions, cinc valors de k i 50 llavors. Amb les variables de base, k = 3 obté una silueta mitjana de 0,567 i els 50 ajustos coincideixen. Amb k = 6, 36 coincideixen amb la llavor 42. La coincidència mesura l’estabilitat i no permet avaluar la precisió predictiva.

## Reproducció

Atura Streamlit amb Ctrl+C. Les proves repeteixen la simulació i contrasten els 20 resums amb la [taula fixa](src/synthetic_stability.json). L’última ordre regenera la taula per a les temporades completes. El tauler la consulta independentment del filtre actiu.

```powershell
python -m pytest tests -q
python -m pylint src tests
python src/study.py
```

**Arnau Guerra González** · IA i Big Data · [Llicència MIT del codi](LICENSE). Les revisions acadèmiques anteriors contenen material de tercers amb drets independents. La demo funciona sense aquests fitxers i la versió actual no els inclou.
