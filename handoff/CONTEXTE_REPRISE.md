# Contexte de reprise (état au 8 décembre 2026, 00 h 15)

Ce document résume la première session Claude Code sur ce dépôt. La mission complète, avec ses règles, est dans
`handoff/MISSION.md` : elle reste en vigueur dans son intégralité (périmètre, interdits, points d'arrêt, langue,
aucun tiret cadratin dans les fichiers écrits, aucun push).

## 1. Ce qui est fait (commité, non poussé)

| Phase | État |
|---|---|
| 0. Lecture et plan | faite, plan validé par l'utilisateur |
| 1. Environnement, code des auteurs | fait : `.venv` Python 3.14.10, `requirements.txt` épinglé, sous-module `third_party/InfoSysTraceSim` au commit `29b46510e2ba0dfa0450440afbe4703c79feb932`, enveloppe `src/tcsm/similarity.py` |
| 2. Validation tableau 8 | faite : 12/12 valeurs (`tests/test_paper_table8.py`, `results/table8_validation.csv`) |
| 3. Contrôle des journaux | fait pour les 4 journaux, aucun écart (`results/log_checks.csv`, `results/log_stats.csv`) |
| 4. Matrices de distances | faites pour les 4 journaux (`results/distances_report.csv` ; `.npy` non versionnés, recalculables en 30 s) |
| 5. Clustering, découverte, évaluation | **fait pour les 3 journaux Copilot ; COG incomplet** (voir section 3) |
| 6. Sorties | CSV, figures et tableaux Copilot faits ; `RESULTS.md` rédigé pour Copilot, section COG à compléter ; README à jour |

Commits (du plus ancien au plus récent) :
```
86601bc Set up environment and wrap the authors' similarity code
4eeb120 Add Table 8 reproduction test for Agg(C1,C2,Cg) and Agg(J1,J2,Jg)
440ec71 Load event logs, check them against the kickoff table, single model
e54de0e Compute distance matrices once per variant and check them
a781f6a Cluster, discover and evaluate the Copilot logs
3c7b8ed Add COG log checks and single model; run discovery with one worker
7dd3ced Add RESULTS.md for the Copilot logs and summary columns in tables
945a2f9 Add --max-size compute-only mode to the cluster stage
ae8740c Add --n-jobs override and document resuming the COG run elsewhere
```
(plus un commit qui ajoute `handoff/` au `.gitignore`).

## 2. Décisions prises avec l'utilisateur (ne pas les remettre en cause)

1. Ordre des événements : tri stable par cas, horodatage, puis `event_index` (journaux Copilot). Vérifié : identique
   à l'ordre `event_index` sur les 3 journaux Copilot.
2. Découverte : `discover_process_tree_inductive` puis `convert_to_petri_net` ; vérifié identique à
   `discover_petri_net_inductive` (fitness et précision égales) sur les 3 journaux Copilot. Le point d'entrée se
   relance avec `PYTHONHASHSEED=0` (exigé par les README des journaux).
3. Coût COG : cache sur disque par ensemble de cas (`results/cache/<journal>/<taille>_<hash>.json`) ; un clustering
   hiérarchique est emboîté, donc beaucoup de clusters sont partagés entre valeurs de k.
4. Comparaison des paires vectorisée (cosinus et Jaccard sur les caractéristiques calculées par le code des
   auteurs), contrôlée contre `cosineDist` et `jaccard_similarity` des auteurs (écart max 3.3e-16).
5. COG : l'utilisateur a choisi de tout calculer (toutes les valeurs de k), en connaissant la durée (plusieurs heures).
6. Version du code des auteurs : `FormalComparison.ipynb` (seule à reproduire le tableau 8). `Evaluation_PO.ipynb`
   (avec parallélisme) ne reproduit que 9/12 valeurs. Question ouverte pour l'encadrant : ne pas changer de version
   sans accord de l'utilisateur.

## 3. Ce qui reste à faire

### 3.1 Terminer le clustering COG

Le cache `results/cache/cog_agent/` (copie dans `handoff/cache_cog_agent/`, 28 fichiers JSON) contient :
le modèle unique (1000 cas), les 24 ensembles de 250 cas ou moins, et 3 gros ensembles (999, 999, 992 cas).
**Restent 9 ensembles : 990, 989, 951, 949, 948, 880, 773, 737, 630 cas.**

Mesures sur la première machine (5,8 Go de RAM) : environ 42 à 48 min et environ 2,5 Go de RAM par gros ensemble
(token-based replay precision ; découverte et fitness négligeables). Le coût n'est pas proportionnel au nombre de cas
(ensemble de 109 cas : 11 s ; de 121 cas : 444 s).

Historique des interruptions (à mentionner dans RESULTS.md, section limites) :
- 7 déc. 12 h 16 : premier lancement, interrompu à la fin d'une session Claude Code sans sous-journal terminé ;
- 7 déc. 15 h 33 : relance détachée ; en parallèle, les 24 petits ensembles via `--max-size 300` (terminé 16 h 08) ;
  3 gros ensembles terminés (16 h 21, 17 h 03, 17 h 47) ; arrêt de la machine (poweroff) à 18 h 24 ;
- reprise prévue sur une seconde machine (16 Go de RAM).

### 3.2 Finaliser les sorties

- `python -m tcsm.run --stages plots report --log cog_agent` si ce n'est pas fait par l'exécution du clustering.
- Vérifier dans `results/summary.csv` les 15 lignes COG (1 `single_model` + 2 mesures × 7 k) et `n_clusters == k`.
- Compléter `RESULTS.md` : ligne d'état en tête, section 5.4 (tableau COG, même format que 5.1 à 5.3), section 6.1
  (ligne COG ; mettre à jour « 21 couples » et les décomptes), section 6.2 (lignes COG), section 7 (COG), section 8
  (temps de calcul COG, interruptions, changement de machine : la colonne `runtime_s` mélange deux machines).
  Les tableaux générés sont dans `results/tables.md`. Chaque chiffre de RESULTS.md doit provenir d'un fichier de
  `results/` : vérifier chaque valeur avec un petit script avant d'écrire (une erreur de transcription a déjà été
  corrigée dans la première session).
- Commit atomique en anglais (pas de push), puis récapitulatif final pour l'utilisateur (section 6).

## 4. Pièges rencontrés

- `pgrep -f "tcsm.run ..."` trouve aussi la ligne de commande du shell qui exécute le test : faux positif « en cours ».
  Vérifier plutôt les processus `multiprocessing.forkserver` ou utiliser `pgrep -f "[t]csm.run"`.
- Les commandes lancées en arrière-plan par Claude Code peuvent être arrêtées à la fin de la session ou en cas de
  mémoire basse : lancer le calcul long avec `setsid nohup ... &` et journaliser dans `results/logs/`.
- Mémoire : environ 2,5 Go par processus de calcul sur les gros ensembles COG. Choisir `--n-jobs` selon la RAM libre
  (garder de la marge pour l'éditeur). Le swap ralentit fortement le calcul (62 min pour le modèle unique en swap).
- Les noms d'activités sont codés en un caractère avant d'appeler le code des auteurs (n-grammes par concaténation).
- Inductive Miner n'est pas monotone : sur mistral avec Agg(J), WP passe de 0.478 (k=4) à 0.405 (k=5) ; vérifié
  reproductible, déjà documenté.
- Sous Windows : préférer WSL2. Sinon, définir `PYTHONHASHSEED=0` dans l'environnement avant de lancer (le
  relancement par `os.execve` se comporte mal sous Windows), et utiliser `.venv\Scripts\python`.
- Reproductibilité entre machines : même version de Python (3.14) et versions épinglées ; sinon Inductive Miner peut
  départager autrement et les modèles COG seraient mélangés entre deux environnements différents.

## 5. Contrôle de reproductibilité à faire sur la nouvelle machine (avant de lancer COG)

1. `.venv/bin/pytest` : 23 tests doivent passer.
2. `python -m tcsm.run --stages env validate checks --log gemini-3-flash-preview --log gemini-3-pro-preview --log mistral-large-latest`
   (le cache Copilot n'est pas copié : les modèles uniques Copilot sont recalculés), puis :
   ```
   .venv/bin/python handoff/compare_csv.py results/log_checks.csv log metric
   .venv/bin/python handoff/compare_csv.py results/log_stats.csv log
   .venv/bin/python handoff/compare_csv.py results/table8_validation.csv variant measure pair
   ```
   Le script compare avec la version commitée en ignorant l'ordre des lignes (la fonction `upsert_csv` place les
   lignes recalculées en fin de fichier, donc `git diff` montre des déplacements même à valeurs égales).
   `results/environment.txt` peut changer (plateforme) : à signaler.
3. `python -m tcsm.run --stages distances --log cog_agent` puis
   `.venv/bin/python handoff/compare_csv.py results/distances_report.csv log measure` (colonnes de temps ignorées).
Si une différence de valeur apparaît, s'arrêter et prévenir l'utilisateur avant de lancer COG.

## 6. Liste de ce qu'a produit la première session (pour la déclaration d'usage de l'IA)

- Lecture et synthèse des PDF de `data/context/` et des README des journaux ; constat que les deux fiches sujet sont
  identiques ; plan de travail.
- Identification, dans les notebooks des auteurs, des deux implémentations des mesures ; module
  `src/tcsm/similarity.py` qui extrait et exécute leurs définitions sans les modifier.
- Code : `config.yaml`, `requirements.txt`, `pyproject.toml`, `.gitignore`, `.gitmodules`, `src/tcsm/` (config,
  data_loading, similarity, distances, clustering, discovery, evaluation, plots, report, run).
- Tests : `tests/test_paper_table8.py`, `tests/test_distances.py`, `tests/test_weighted_metrics.py` (23 tests).
- Résultats générés par le code : `results/*.csv`, `results/figures/` (6 figures Copilot), `results/tables.md`,
  `results/environment.txt`, `results/sample/distances_report.csv`, cache COG.
- Documents : `README.md` (réécrit), `RESULTS.md` (Copilot complet, COG partiel), ce dossier `handoff/`.
- Commits listés en section 1.
