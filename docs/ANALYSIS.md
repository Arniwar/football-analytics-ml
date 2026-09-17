# Metodologia i diccionari de dades

## Unitat d'anàlisi

Cada fila original és un partit. Per calcular mètriques d'equip, cada partit es
transforma en dues observacions: una per al local i una per al visitant. Així es
reconcilien partits, punts i gols sense mantenir dues fórmules independents.

## Variables originals utilitzades

| Variable | Significat | Validació |
|---|---|---|
| `Season` | Temporada futbolística | Format `YYYY-YY` o `YYYY-YYYY` i anys coherents |
| `Date` | Data del partit | Data real en format original `DD-MM-YYYY` |
| `HomeTeam` | Equip local | Text no buit i alias normalitzats |
| `AwayTeam` | Equip visitant | Text no buit i diferent del local |
| `FTHG` | Gols finals del local | Enter no negatiu |
| `FTAG` | Gols finals del visitant | Enter no negatiu |
| `FTR` | Resultat final: H, D o A | Coherent amb els gols finals |

Les variables del descans no intervenen en l'anàlisi. El CSV original no es
reescriu.

## Mètriques derivades

| Mètrica | Càlcul | Interpretació |
|---|---|---|
| Punts | 3 victòria, 1 empat, 0 derrota | Acumulació en el període |
| Punts per partit | Punts / partits | Rendiment comparable |
| Gols per partit | Gols marcats / partits | Producció ofensiva |
| Gols encaixats per partit | Gols encaixats / partits | Solidesa defensiva |
| Avantatge local | Punts/partit a casa − punts/partit fora | Diferència descriptiva de localia |
| Regularitat | Desviació estàndard dels punts/partit estacionals | Variació entre temporades disputades |
| Porteries a zero | Partits sense encaixar / partits | Freqüència defensiva |

La regularitat només considera temporades amb participació. Amb una sola
temporada es mostra zero perquè no hi ha variació observable; no implica que el
rendiment futur sigui estable.

## Cobertura

Les temporades 1995-96 i 1996-97 tenen 22 equips i 462 partits. De 1997-98 a
2024-25 hi ha 20 equips i 380 partits. La temporada 2025-26 té 100 partits i es
marca com a incompleta. La validació de cobertura s'ha d'aplicar abans de
filtrar per equip o per un subconjunt temporal.

## Interpretació dels nous apartats

L'avantatge local mostra una diferència observada. Pot estar relacionat amb el
nivell dels equips, l'època, la selecció de temporades o altres factors; no és
una estimació causal.

El gràfic atac-defensa inverteix l'eix de gols encaixats perquè la zona superior
representi una millor defensa. La mida del punt indica temporades disputades i
el color, punts per partit.

L'evolució temporal manté buits quan un club no va jugar a Primera. Els canvis
interanuals només es calculen entre observacions consecutives disponibles del
mateix equip i es presenten com a descripció, no com a pronòstic.

## Limitacions

- El dataset només conté marcadors, resultat, equips, data i temporada.
- No hi ha xG, tirs, possessió, jugadors, entrenadors ni pressupostos.
- Els noms són identificadors simplificats, no denominacions oficials.
- L'aforament disponible és una fotografia sense data i queda fora del model.
- Les comparacions de tota l'era no controlen canvis tàctics o econòmics.
- KMeans pressuposa grups compactes en distància euclidiana i és exploratori.
