# Model card: agrupació de perfils d'equips

## Objectiu

Agrupar els 47 equips que han participat en LaLiga entre 1995-96 i 2024-25
segons el seu rendiment mitjà. El model ajuda a explorar perfils; no prediu
partits, classificacions futures ni probabilitats de victòria.

## Dades i variables

Una observació representa un equip agregat durant el període actiu. Les cinc
variables són punts, gols marcats, gols encaixats, punts a casa i punts fora,
totes expressades per partit. `StandardScaler` evita que una unitat domini per
escala. `random_state=42` i `n_init=20` fan reproduïble l'ajust.

No s'utilitzen totals acumulats, perquè confonen rendiment amb permanència a
Primera. Tampoc s'utilitza `total_goals`, que duplicava gols locals i visitants,
ni capacitat de l'estadi, que no té dimensió temporal documentada.

## Selecció i resultats

| k | Silhouette | Inèrcia | Grup mínim |
|---:|---:|---:|---:|
| 2 | 0,478 | 114,358 | 12 |
| 3 | 0,418 | 63,075 | 3 |
| 4 | 0,367 | 45,290 | 2 |
| 5 | 0,381 | 31,562 | 2 |
| 6 | 0,339 | 25,171 | 2 |

`k=2` separa millor els grups segons silhouette. També es desa `k=4` perquè és
la configuració demanada a l'exercici original i ofereix més detall descriptiu.
En aquest model, el nivell superior conté Barcelona i Real Madrid.

Les etiquetes numèriques de KMeans són arbitràries. `performance_tier` les
ordena a posteriori per la mitjana de punts per partit; no forma part de
l'entrenament.

## Riscos i ús responsable

Equips amb poques temporades poden tenir mitjanes més sensibles a una etapa
concreta. Els grups depenen del període seleccionat i poden canviar al filtrar.
No s'han d'interpretar com categories oficials, causalitat ni valor econòmic.

Els fitxers pickle només s'han de carregar si provenen d'aquest repositori. El
paquet inclou model, escalador, variables, nombre de clústers i període. Cal
regenerar-lo si canvien les dades, les variables o la versió incompatible de
scikit-learn.
