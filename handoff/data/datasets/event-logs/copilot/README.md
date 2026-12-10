# Journaux d'événements Copilot (version anonymisée)

Traces d'exécution d'un même agent conversationnel (copilote), exécuté avec
trois grands modèles de langage différents. Chaque modèle a son propre journal :
les trois journaux sont à traiter séparément, comme trois agents distincts.

## Fichiers

Chaque journal est fourni au format CSV (un événement par ligne) et au format
XES (lisible avec `pm4py.read_xes`).

| Journal | Fichiers |
|---|---|
| gemini-3-flash-preview | `copilot_gemini-3-flash-preview.csv` / `.xes` |
| gemini-3-pro-preview | `copilot_gemini-3-pro-preview.csv` / `.xes` |
| mistral-large-latest | `copilot_mistral-large-latest.csv` / `.xes` |

## Chiffres clés

| Journal | Cas | Événements | Activités | Variantes | Longueur (min / médiane / max) | Cas sans `end` | Échecs d'outil | Événements parallèles |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| gemini-3-flash-preview | 170 | 1 972 | 16 | 141 | 6 / 9 / 45 | 33 | 0 | 916 |
| gemini-3-pro-preview | 174 | 1 685 | 16 | 89 | 5 / 8 / 43 | 13 | 17 | 249 |
| mistral-large-latest | 172 | 1 371 | 16 | 81 | 2 / 8 / 14 | 18 | 29 | 521 |

Modèle unique découvert sur chaque journal complet (méthode de référence
ci-dessous). C'est le point de comparaison du clustering :

| Journal | Fitness | Précision |
|---|---:|---:|
| gemini-3-flash-preview | 1,00 | 0,20 |
| gemini-3-pro-preview | 1,00 | 0,24 |
| mistral-large-latest | 1,00 | 0,34 |

Ne comparez des précisions qu'au sein d'un même journal (clustering contre
modèle unique, ou une mesure contre l'autre), jamais d'un journal à l'autre.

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

| Colonne (CSV) | Clé XES | Description |
|---|---|---|
| `case_id` | `concept:name` (trace) | Identifiant de la session |
| `llm` | `llm` (trace) | Modèle de langage utilisé par l'agent |
| `event_index` | `event_index` | Position de l'événement dans la trace (à partir de 0) |
| `activity` | `concept:name` | Activité (voir ci-dessous) |
| `timestamp` | `time:timestamp` | Horodatage (voir ci-dessous) |
| `event_type` | `event_type` | `interaction` (`start`, `end`) ou `tool` (appel d'outil) |
| `parallel_batch_id` | `parallel_batch_id` | Identifiant du lot d'appels lancés en parallèle ; vide sinon |
| `result_status` | `result_status` | `success` ou `failure` pour un appel d'outil ; vide sinon |
| `error_type` | `error_type` | Type d'erreur en cas d'échec (`tool_error`) ; vide sinon |

## Activités

- `start` : début de la session (requête de l'utilisateur)
- `end` : fin de la session (réponse de l'agent)
- `A01` à `A15` : outils appelés par l'agent. Les noms sont volontairement
  opaques : un code correspond au même outil dans les trois journaux, mais la
  signification des outils n'est pas fournie. Chaque journal n'utilise que
  14 de ces 15 outils.

## Points d'attention

- **Horodatages** : ce sont les dates réelles d'exécution : du 25 février au
  2 mars 2026 (gemini-3-flash-preview), le 26 mars (mistral-large-latest), du
  3 au 7 avril (gemini-3-pro-preview).
- **Appels parallèles** : les événements d'un même lot `parallel_batch_id`
  ont le même horodatage. Leur ordre dans la trace suit l'ordre d'enregistrement
  (`event_index`), qui est arbitraire. Si l'ordre compte pour votre méthode,
  triez sur `event_index`, pas sur `timestamp` seul.
- **Sessions incomplètes** : certaines sessions n'ont pas d'événement `end`
  (l'agent n'a pas produit de réponse finale). Elles sont conservées.
- **Données retirées** : identifiants internes, consommation de tokens (non
  comparable entre modèles), durées d'exécution et messages d'erreur détaillés.
