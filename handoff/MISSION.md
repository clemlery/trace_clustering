# Mission : réalisation pratique M1 du projet « Trace clustering des traces d'agents IA à l'aide de mesures de similarités »

Tu travailles dans le dépôt Git d'un étudiant de M1 Informatique (La Rochelle Université, 2026-2027). Le groupe M1 a le rôle de développeurs : il réalise la partie expérimentale. L'état de l'art, la rédaction des rapports et la soutenance ne font PAS partie de ta mission.

Réponds-moi en français. Code, identifiants, noms de fichiers et commentaires en anglais. N'utilise aucun tiret cadratin dans les fichiers que tu écris.

## 1. Question de recherche (cadre à ne pas dépasser)

« Les mesures de similarité structurelle de Schreiber et al. (2026) permettent-elles d'obtenir un trace clustering pertinent sur des traces d'agents IA ? »

On veut savoir :
- si les clusters donnent des modèles de meilleure qualité qu'un modèle unique (précision pondérée plus élevée, fitness pondérée proche) et plus simples (moins d'opérateurs) ;
- laquelle des deux mesures, Agg(C1,C2,Cg) ou Agg(J1,J2,Jg), s'en sort le mieux.

## 2. Ressources disponibles

```
data/context/                      documents de contexte (PDF)
  Clement_Adande_Trace_Clustering_2026-2027.pdf     fiche sujet
  Clement_Adande_Trace_Clustering_2026-2027-2.pdf   autre version de la fiche sujet
  kickoff-tcsm.pdf                 diaporama de lancement (travail attendu, évaluation, points d'attention)
  Description Projet.pdf, PresentationEC.pdf        modalités de l'EC
  rapport_intermédiaire_m1.pdf     notre rapport intermédiaire (méthodes et planning annoncés)
  papiers/Schreiber et al. - 2026 - ...pdf          article de référence des mesures
  papiers/Song et al. - 2008 - ...pdf               article fondateur du trace clustering
data/datasets/event-logs/
  cog/cog_agent_qwen3.5-27B-FP8.csv + README.md
  copilot/copilot_gemini-3-flash-preview.csv, copilot_gemini-3-pro-preview.csv, copilot_mistral-large-latest.csv + README.md
```

Code des auteurs des mesures : https://github.com/promilab/InfoSysTraceSim

`data/` est en lecture seule : ne modifie, ne déplace et ne supprime aucun fichier dedans.

## 3. Ce que tu dois faire, et seulement cela

Pour chaque journal (4 journaux) et chaque mesure (2 mesures) :

1. Reproduire Agg(C1,C2,Cg) = C1 + C2 + Cg et Agg(J1,J2,Jg) = J1 + J2 + Jg à partir du code des auteurs.
2. Construire la matrice de distances entre traces.
3. Appliquer un clustering hiérarchique agglomératif sur cette matrice précalculée.
4. Découvrir un modèle par cluster avec Inductive Miner (PM4Py).
5. Évaluer chaque clustering pour plusieurs valeurs de k :
   - fitness Fi et précision Pi du modèle de chaque cluster sur son sous-journal, puis
     WF = Σ (ni/N)·Fi et WP = Σ (ni/N)·Pi (ni : cas du cluster i, N : cas du journal) ;
   - nombre d'opérateurs de chaque arbre de processus : boucle, choix exclusif, parallélisme, séquence ;
   - comparaison au modèle unique découvert sur tout le journal (mêmes calculs).
6. Comparer les deux mesures, à k fixé et sur l'ensemble des k, et rapporter les résultats de façon factuelle.

## 4. Hors périmètre (interdit sauf demande explicite de ma part)

- Toute autre mesure de similarité (Levenshtein, n-grammes seuls, embeddings, etc.), y compris « pour comparer ».
- Tout autre algorithme de clustering (k-medoids, DBSCAN, spectral...) ou de découverte (Heuristic Miner, Alpha, Split Miner...).
- Le réglage du seuil de bruit d'Inductive Miner : utilise l'Inductive Miner par défaut (sans filtrage de bruit).
- Les indices internes de clustering (silhouette, etc.), l'optimisation automatique de k, le benchmark de plusieurs linkages.
- L'utilisation des attributs autres que le flot de contrôle (tokens, arguments, durées) : seule la suite ordonnée des activités de chaque cas compte.
- La modification du code des auteurs : tu l'enveloppes, tu ne le réécris pas.
- L'état de l'art, la rédaction du rapport (LaTeX ou autre), les diapositives de soutenance.
- Toute dépendance, base de données, interface ou service non nécessaire au pipeline.

Si une étape te semble demander quelque chose hors de cette liste, arrête-toi et pose-moi la question.

## 5. Déroulé imposé

### Phase 0 : lecture et plan (puis STOP)
- Lis les PDF de `data/context/` (en priorité le diaporama de lancement, la fiche sujet, l'article de Schreiber et al., notre rapport intermédiaire) et les deux README des journaux.
- Compare les deux versions de la fiche sujet et signale toute différence.
- Si notre rapport intermédiaire annonce un choix méthodologique (valeurs de k, linkage, échantillonnage, répartition des tâches), reprends-le ; s'il contredit le diaporama de lancement ou la fiche sujet, signale la contradiction au lieu de trancher.
- Inspecte l'en-tête et quelques lignes de chaque CSV : identifie les colonnes cas, activité, horodatage.
- Présente-moi un plan court (arborescence, modules, paramètres par défaut, ordre d'exécution, temps de calcul estimé) et ATTENDS mon « go » avant d'écrire du code.

### Phase 1 : environnement et code des auteurs
- Environnement virtuel Python, `requirements.txt` avec versions épinglées (pm4py, numpy, scipy, scikit-learn, pandas, matplotlib, pyyaml, pytest ; rien d'autre sans justification).
- Clone InfoSysTraceSim dans `third_party/InfoSysTraceSim`, note le hash du commit utilisé dans le README. Si le dépôt est inaccessible, arrête-toi et préviens-moi : ne réimplémente pas les mesures de mémoire.
- Lis le code des auteurs, identifie les fonctions qui calculent C1, C2, Cg, J1, J2, Jg et leurs agrégations, et écris un module d'enveloppe dans notre code.
- Vérifie la convention : ce sont des DISTANCES (0 = traces identiques) ; Agg est une somme, donc peut dépasser 1. Si le code des auteurs renvoie des similarités, convertis explicitement et documente-le.

### Phase 2 : validation (bloquante)
Reproduis le tableau 8 de Schreiber et al. (2026) : distances entre σ0 et σ3 à σ8 (traces de la figure 3 de l'article ; récupère-les dans le dépôt des auteurs si elles y sont, sinon lis la figure dans le PDF et montre-moi les traces retenues).

| | s(σ0,σ3) | s(σ0,σ4) | s(σ0,σ5) | s(σ0,σ6) | s(σ0,σ7) | s(σ0,σ8) |
|---|---|---|---|---|---|---|
| Agg(C1,C2,Cg) | 0.600 | 1.100 | 1.000 | 0.759 | 0.629 | 0.798 |
| Agg(J1,J2,Jg) | 0.750 | 1.417 | 1.000 | 0.952 | 0.952 | 1.167 |

- Écris ce contrôle sous forme de test pytest (`tests/test_paper_table8.py`, tolérance 1e-3).
- Si une valeur ne correspond pas : arrête-toi, montre l'écart et tes hypothèses. N'ajuste rien pour « faire passer » le test et ne passe pas aux journaux d'agents.

### Phase 3 : chargement et contrôle des journaux
- Charge chaque CSV avec pandas, trie les événements par horodatage dans chaque cas, convertis au format PM4Py (`pm4py.format_dataframe`).
- Calcule les statistiques : cas, événements, activités, variantes, ratio variantes/cas, longueur min/médiane/max.
- Découvre le modèle unique (Inductive Miner sur tout le journal) et calcule sa fitness et sa précision par token-based replay.
- Compare au tableau du diaporama de lancement (diapo 8) :

| Journal | Cas | Événements | Activités | Variantes | Long. min/méd/max | Fitness | Précision |
|---|---|---|---|---|---|---|---|
| cog_agent | 1 000 | 67 587 | 21 | 999 | 7 / 57 / 243 | 1,00 | 0,07 |
| gemini-3-flash-preview | 170 | 1 972 | 16 | 141 | 6 / 9 / 45 | 1,00 | 0,20 |
| gemini-3-pro-preview | 174 | 1 685 | 16 | 89 | 5 / 8 / 43 | 1,00 | 0,24 |
| mistral-large-latest | 172 | 1 371 | 16 | 81 | 2 / 8 / 14 | 1,00 | 0,34 |

  Le fichier COG fourni s'appelle `cog_agent_qwen3.5-27B-FP8.csv` : vérifie qu'il correspond bien à ce journal. Tout écart est documenté dans `results/log_checks.csv` et signalé, jamais corrigé en silence.

### Phase 4 : matrices de distances
- Calcule les caractéristiques de chaque trace UNE seule fois (idéalement une fois par variante, puis réindexation vers les traces), puis compare les paires.
- Commence sur un échantillon aléatoire de 200 traces (graine fixée dans la config) pour mesurer le temps, puis passe aux journaux complets (COG : environ 500 000 paires).
- Contrôles automatiques : matrice symétrique, diagonale nulle, valeurs ≥ 0, aucune valeur NaN ; traces identiques à distance 0.
- Sauvegarde chaque matrice en `.npy` avec l'ordre des identifiants de cas.

### Phase 5 : clustering, découverte, évaluation
- Clustering hiérarchique agglomératif sur matrice précalculée : `scipy.cluster.hierarchy.linkage` sur `squareform(D, checks=True)` puis `fcluster(..., criterion="maxclust")`, ou `AgglomerativeClustering(metric="precomputed")`. Linkage par défaut : `average` (paramètre de config). Jamais `ward`.
- Valeurs de k : celles de notre rapport intermédiaire si elles y figurent, sinon k ∈ {2, 3, 4, 5, 6, 8, 10} (paramètre de config). Vérifie que fcluster donne bien k clusters et note-le sinon.
- Pour chaque cluster : sous-journal, `pm4py.discover_process_tree_inductive`, conversion en réseau de Petri, fitness (`pm4py.fitness_token_based_replay`, valeur `log_fitness`) et précision (`pm4py.precision_token_based_replay`). Utilise exactement les mêmes fonctions pour le modèle unique.
- Comptage des opérateurs en parcourant l'arbre de processus : LOOP, XOR, PARALLEL, SEQUENCE (et un compteur « other » si un autre opérateur apparaît).
- Petits clusters : rapporte le nombre de singletons et la part des cas dans des clusters de taille ≤ 2. Ne les filtre pas : ils gonflent artificiellement la précision et doivent rester visibles dans les résultats.

### Phase 6 : sorties
- `results/summary.csv` : une ligne par (journal, mesure, k), plus une ligne « single_model » par journal. Colonnes au minimum : log, measure, k, n_cases, WF, WP, n_singletons, share_small_clusters, cluster_sizes, ops_loop, ops_xor, ops_parallel, ops_sequence, ops_total, ops_total_mean_per_cluster, runtime_s.
- `results/clusters.csv` : une ligne par cluster (journal, mesure, k, cluster_id, ni, Fi, Pi, opérateurs).
- `results/figures/` : pour chaque journal, WF et WP en fonction de k (deux mesures + ligne horizontale du modèle unique), et nombre d'opérateurs en fonction de k. Figures PNG lisibles, axes et légendes en français.
- `RESULTS.md` (en français, factuel, sans interprétation au-delà des chiffres) : statistiques des journaux, résultat de la validation du tableau 8, tableaux WF / WP / opérateurs par journal, comparaison des deux mesures à k fixé et sur l'ensemble des k, comparaison au modèle unique, écarts constatés, limites techniques rencontrées. Pas de rédaction de rapport.

## 6. Exigences d'ingénierie

- Arborescence : `src/tcsm/` (config, data_loading, similarity, distances, clustering, discovery, evaluation, plots), `tests/`, `third_party/`, `results/`, `config.yaml`, `requirements.txt`, point d'entrée unique `python -m tcsm.run --config config.yaml` (avec option pour un seul journal ou l'échantillon).
- Tous les paramètres (chemins, colonnes, mesures, k, linkage, taille d'échantillon, graine) dans `config.yaml`, rien en dur.
- Graine aléatoire fixée et enregistrée ; versions des bibliothèques consignées.
- Tests pytest : tableau 8, propriétés des matrices de distances, calcul de WF/WP sur un exemple jouet calculable à la main.
- Mets à jour le `README.md` racine : installation, commande d'exécution, commit du code des auteurs, emplacement des résultats.
- Commits Git atomiques à la fin de chaque phase, messages clairs en anglais. Pas de push. Ne commite ni l'environnement virtuel ni les matrices `.npy` volumineuses (ajoute-les au `.gitignore`), mais commite les CSV de résultats et les figures.

## 7. Règles de conduite

- N'invente aucune valeur, référence ou fait. Toute valeur de RESULTS.md doit provenir d'un fichier de `results/` produit par le code.
- Si une information manque ou est ambiguë (colonnes, choix de méthode, écart avec les documents), signale-le et propose la question à poser à l'encadrant (Clément Adandé) au lieu de supposer.
- Arrête-toi et demande-moi avant de continuer : après la phase 0, en cas d'échec de la validation (phase 2), si un calcul dépasse environ 30 minutes, ou si une étape sort du périmètre de la section 4.
- À la fin, donne-moi un récapitulatif court : ce qui a été fait, où sont les résultats, les écarts et points ouverts, et la liste factuelle de ce que tu as produit (pour la déclaration d'usage de l'IA du rapport).
