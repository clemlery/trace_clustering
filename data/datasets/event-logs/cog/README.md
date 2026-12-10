# Journal d'événements COG

Traces d'exécution d'un agent IA (`cog_agent`) qui joue à des jeux textuels de
cuisine (TextWorld, jeu de données de la compétition COG 2019). Dans chaque
partie, l'agent doit explorer la maison, lire la recette, réunir et préparer les
ingrédients, puis manger le repas. Chaque commande du jeu est un outil appelé par
l'agent.

- Agent développé avec Google Agent Development Kit
- Modèle de langage : Qwen3.5-27B-FP8, servi par vLLM
- Traces collectées avec Langfuse, puis converties en journal d'événements

## Fichier

| Fichier | Contenu |
|---|---|
| `cog_agent_qwen3.5-27B-FP8.csv` | Journal au format tabulaire, un événement par ligne |

Chargement avec PM4Py :

```python
import pandas as pd
import pm4py

df = pd.read_csv("cog_agent_qwen3.5-27B-FP8.csv")
log = pm4py.format_dataframe(df, case_id="case_id", activity_key="activity",
                             timestamp_key="timestamp")
```

## Chiffres clés

- 1 000 cas (parties), 67 587 événements, 21 activités
- Longueur des traces : 7 à 243 événements (médiane 57)
- 999 variantes : presque chaque partie suit un chemin différent
- Collecte : du 1er au 8 juillet 2026
- Modèle unique découvert sur tout le journal (méthode de référence ci-dessous) :
  fitness 1,00, précision 0,07. C'est le point de comparaison du clustering.
  Le calcul de la précision prend environ 15 minutes sur le journal complet.

## Méthode de référence

Tous les chiffres de fitness et de précision du projet utilisent la même méthode :

- découverte : `pm4py.discover_petri_net_inductive(log)`, avec les réglages par
  défaut (seuil de bruit 0) ;
- fitness : `pm4py.fitness_token_based_replay(log, net, im, fm)["log_fitness"]` ;
- précision : `pm4py.precision_token_based_replay(log, net, im, fm)`, sur toutes
  les traces ;
- lancer Python avec la variable d'environnement `PYTHONHASHSEED=0` : Inductive
  Miner départage certaines égalités dans un ordre qui en dépend, et le modèle
  peut changer d'une exécution à l'autre sans elle.

## Colonnes

| Colonne | Description |
|---|---|
| `case_id` | Identifiant de la partie |
| `activity` | Activité (voir ci-dessous) |
| `timestamp` | Horodatage de l'événement (dates réelles) |
| `event_type` | `interaction` (requête initiale), `tool` (commande du jeu) ou `lifecycle` (fin de session) |
| `total_tokens`, `prompt_tokens`, `completion_tokens` | Tokens consommés par l'appel au modèle de langage ; vide pour certains événements |
| `tool_args` | Arguments de la commande, en JSON (ex. `{"direction": "south"}`) |
| `result_status` | `success` pour un appel d'outil ; vide sinon |
| `duration_ms` | Durée de l'appel, en millisecondes |
| `error_type`, `error_detail` | Erreurs éventuelles (vides dans ce journal) |

## Activités

| Type | Activités (nombre d'événements) |
|---|---|
| Début de session | `user_request` (1 000) |
| Déplacement et observation | `go` (23 771), `examine` (10 032), `look` (3 813), `inventory` (2 869) |
| Manipulation d'objets | `take_from` (8 032), `take` (5 924), `open` (2 833), `put_on` (1 928), `drop` (1 451), `close` (176), `insert_into` (140) |
| Préparation | `cook` (1 092), `slice` (946), `chop` (579), `dice` (571), `prepare_meal` (1 005) |
| Consommation | `eat` (425), `drink` (12) |
| Fin de session | `end_session_success` (987), `end_session_failure` (1) |

## Points d'attention

- **Sessions sans fin** : 12 parties n'ont pas d'événement de fin de session.
- **Fin de session et victoire** : `end_session_success` indique que la session
  s'est terminée normalement, pas que la partie a été gagnée. Il couvre aussi
  bien des parties gagnées que perdues ou non terminées. Le résultat de la partie
  n'est pas dans ce journal.
- **Taille** : avec 1 000 traces, une mesure qui compare les traces deux à deux
  doit traiter environ 500 000 paires. Commencez sur un échantillon.
- **Flot de contrôle** : le projet n'utilise que la suite ordonnée des activités
  de chaque cas. Les autres colonnes peuvent être ignorées.
