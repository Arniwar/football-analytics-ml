"""
Exercici 1: càrrega del dataset i anàlisi exploratòria.

Llegeixo el CSV de partits, elimino les columnes de resultat al descans perquè
l’enunciat demana treballar només amb dades finals, i genero boxplots per
comparar visualment FTHG i FTAG. Les figures les deso amb el meu nom i la data
al nom del fitxer per identificar l’autoria de les sortides.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import config
from data_validation import prepare_matches


def load_and_eda(file_path: str) -> pd.DataFrame:
    """
    Carrego totes les temporades, normalitzo alias i valido els partits.

    Retorno les set columnes del resultat final, amb Date de tipus datetime.
    La selecció de temporades completes es fa explícitament des de main.
    El CSV original no es modifica i les dades invàlides generen ValueError.
    """
    return prepare_matches(pd.read_csv(file_path))


def plot_home_away_goals(data: pd.DataFrame) -> None:
    """
    Dibuixo dos boxplots (local i visitant) en una mateixa figura.

    Faig ``dropna()`` abans del boxplot per evitar advertències si hi ha valors
    buits; creo la carpeta ``img`` si encara no existeix.
    """
    Path(config.IMG_PATH).mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(10, 5))

    plt.subplot(1, 2, 1)
    plt.boxplot(data["FTHG"].dropna())
    plt.title("Distribució de gols locals")
    plt.ylabel("Nombre de gols")
    plt.xticks([1], ["FTHG"])

    plt.subplot(1, 2, 2)
    plt.boxplot(data["FTAG"].dropna())
    plt.title("Distribució de gols visitants")
    plt.ylabel("Nombre de gols")
    plt.xticks([1], ["FTAG"])

    plt.suptitle("Distribució de gols locals i visitants")
    plt.tight_layout()

    plt.savefig(f"{config.IMG_PATH}/exercise_01_goal_boxplots.png", dpi=150)
    plt.close()
