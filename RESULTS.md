# Résultats : trace clustering de traces d'agents IA avec les mesures de Schreiber et al. (2026)

Ce document rapporte les résultats produits par le code du dépôt. Toutes les valeurs proviennent des fichiers de
`results/` (principalement `summary.csv`, `clusters.csv`, `log_checks.csv`, `log_stats.csv`,
`table8_validation.csv`, `distances_report.csv`). Les tableaux complets générés depuis ces fichiers sont dans
`results/tables.md`. Les valeurs sont arrondies à 3 décimales.

**État : les quatre journaux sont terminés. Le clustering COG a été achevé sur une seconde machine (section 8).**

## 1. Paramètres

| Paramètre | Valeur |
|---|---|
| Mesures | Agg(C1,C2,Cg) = C1 + C2 + Cg ; Agg(J1,J2,Jg) = J1 + J2 + Jg (distances, valeurs dans [0, 3]) |
| Code des auteurs | InfoSysTraceSim, commit `29b46510e2ba0dfa0450440afbe4703c79feb932`, notebook `FormalComparison.ipynb` |
| Clustering | hiérarchique agglomératif, `scipy.cluster.hierarchy.linkage(method="average")` sur `squareform(D)`, coupe `fcluster(criterion="maxclust")` |
| Valeurs de k | 2, 3, 4, 5, 6, 8, 10 (le rapport intermédiaire n'en fixe pas) |
| Découverte | `pm4py.discover_process_tree_inductive` (sans filtrage de bruit), conversion en réseau de Petri |
| Qualité | `fitness_token_based_replay(...)["log_fitness"]`, `precision_token_based_replay`, sur le sous-journal du cluster |
| Pondération | WF = Σ (ni/N)·Fi, WP = Σ (ni/N)·Pi |
| Ordre des événements | tri stable par cas, horodatage, puis `event_index` (journaux Copilot) |
| Reproductibilité | `PYTHONHASHSEED=0`, graine 42, Python 3.14.10, pm4py 2.7.23.16 (`results/environment.txt`) |

Pour chaque journal et chaque valeur de k, `fcluster` a renvoyé exactement k clusters (colonne `n_clusters` de
`summary.csv`).

## 2. Validation : tableau 8 de Schreiber et al. (2026)

Traces de la figure 3, identiques à celles définies dans `FormalComparison.ipynb` : σ0 = ⟨A,B,C,D⟩,
σ3 = ⟨C,D,A,B⟩, σ4 = ⟨A,X,Y,D⟩, σ5 = ⟨C,A,D,B⟩, σ6 = ⟨A,B,B,C,C,D⟩, σ7 = ⟨A,B,C,D,A,D⟩, σ8 = ⟨A,B,D,A,C,D⟩.

| | s(σ0,σ3) | s(σ0,σ4) | s(σ0,σ5) | s(σ0,σ6) | s(σ0,σ7) | s(σ0,σ8) |
|---|---|---|---|---|---|---|
| Agg(C1,C2,Cg), article | 0.600 | 1.100 | 1.000 | 0.759 | 0.629 | 0.798 |
| Agg(C1,C2,Cg), calculé (`FormalComparison`) | 0.600 | 1.100 | 1.000 | 0.759 | 0.629 | 0.798 |
| Agg(C1,C2,Cg), calculé (`Evaluation_PO`) | 0.600 | 1.100 | 1.553 | 0.759 | 0.629 | 0.928 |
| Agg(J1,J2,Jg), article | 0.750 | 1.417 | 1.000 | 0.952 | 0.952 | 1.167 |
| Agg(J1,J2,Jg), calculé (`FormalComparison`) | 0.750 | 1.417 | 1.000 | 0.952 | 0.952 | 1.167 |
| Agg(J1,J2,Jg), calculé (`Evaluation_PO`) | 0.750 | 1.417 | 1.667 | 0.952 | 0.952 | 1.167 |

- Version `FormalComparison` : 12 valeurs sur 12 identiques à l'article (tolérance 1e-3, test
  `tests/test_paper_table8.py`). C'est la version utilisée pour toutes les expériences.
- Version `Evaluation_PO` (celle des notebooks des journaux réels, avec détection du parallélisme) : 9 valeurs sur
  12 identiques ; écarts sur s(σ0,σ5) pour les deux mesures et sur s(σ0,σ8) pour Agg(C1,C2,Cg).

## 3. Journaux d'événements

| Journal | Cas | Événements | Activités | Variantes | Var./cas | Long. min / méd. / max | Fitness | Précision | Opérateurs |
|---|---|---|---|---|---|---|---|---|---|
| cog_agent | 1000 | 67587 | 21 | 999 | 0.999 | 7 / 57 / 243 | 1.000 | 0.073 | 43 |
| gemini-3-flash-preview | 170 | 1972 | 16 | 141 | 0.829 | 6 / 9 / 45 | 1.000 | 0.204 | 30 |
| gemini-3-pro-preview | 174 | 1685 | 16 | 89 | 0.511 | 5 / 8 / 43 | 1.000 | 0.240 | 29 |
| mistral-large-latest | 172 | 1371 | 16 | 81 | 0.471 | 2 / 8 / 14 | 1.000 | 0.342 | 34 |

Les colonnes Fitness, Précision et Opérateurs concernent le modèle unique découvert sur tout le journal.
Les 36 valeurs comparées au tableau de la diapositive 8 du diaporama de lancement (cas, événements, activités,
variantes, longueurs, fitness et précision arrondies à 2 décimales) correspondent toutes (`results/log_checks.csv`).
La fitness du modèle unique de gemini-3-pro-preview vaut 0.99984 (affichée 1,00 dans le diaporama).
Le fichier `cog_agent_qwen3.5-27B-FP8.csv` correspond au journal cog_agent du diaporama.

Nombre d'opérateurs du modèle unique (boucle / xor / parallèle / séquence) : cog_agent 17 / 21 / 4 / 1,
gemini-3-flash-preview 7 / 15 / 2 / 6, gemini-3-pro-preview 7 / 14 / 3 / 5, mistral-large-latest 8 / 16 / 4 / 6.

## 4. Matrices de distances

| Journal | Mesure | Traces | Variantes | Paires | Médiane | Max | Écart max avec les fonctions des auteurs |
|---|---|---|---|---|---|---|---|
| cog_agent | Agg(C1,C2,Cg) | 1000 | 999 | 499500 | 0.829 | 2.844 | 3.3e-16 |
| cog_agent | Agg(J1,J2,Jg) | 1000 | 999 | 499500 | 1.929 | 2.717 | 3.3e-16 |
| gemini-3-flash-preview | Agg(C1,C2,Cg) | 170 | 141 | 14365 | 1.185 | 2.584 | 2.2e-16 |
| gemini-3-flash-preview | Agg(J1,J2,Jg) | 170 | 141 | 14365 | 1.681 | 2.598 | 2.2e-16 |
| gemini-3-pro-preview | Agg(C1,C2,Cg) | 174 | 89 | 15051 | 0.888 | 2.387 | 2.2e-16 |
| gemini-3-pro-preview | Agg(J1,J2,Jg) | 174 | 89 | 15051 | 1.417 | 2.525 | 2.2e-16 |
| mistral-large-latest | Agg(C1,C2,Cg) | 172 | 81 | 14706 | 0.847 | 2.413 | 2.2e-16 |
| mistral-large-latest | Agg(J1,J2,Jg) | 172 | 81 | 14706 | 1.280 | 2.567 | 2.2e-16 |

- Les caractéristiques sont calculées une fois par variante avec le code des auteurs ; les distances cosinus et
  Jaccard sont ensuite calculées de façon vectorisée et comparées aux fonctions `cosineDist` et
  `jaccard_similarity` des auteurs sur environ 2 000 paires tirées au hasard par journal (dernière colonne).
- Les 8 matrices passent les contrôles automatiques : symétrie, diagonale nulle, valeurs positives ou nulles, aucune
  valeur NaN, distance nulle entre traces identiques.
- Temps de calcul pour COG (1000 traces), mesurés sur la seconde machine (section 8) : 0,7 s pour les
  caractéristiques, 0,16 s pour les paires. Sur l'échantillon de 200 traces (`results/sample/distances_report.csv`,
  première machine) : 0,8 s et 0,07 s.

## 5. Résultats par journal

Colonnes : WF, WP ; « singletons » : nombre de clusters d'un seul cas ; « part ≤ 2 » : part des cas dans des clusters
de taille 1 ou 2 ; « total ops » : somme des opérateurs (boucle + xor + parallèle + séquence) sur les modèles des
k clusters ; « ops / modèle » : total ops / k. Aucun opérateur d'un autre type n'est apparu.
Figures : `results/figures/<journal>_wf_wp.png` et `results/figures/<journal>_operators.png`.

### 5.1 gemini-3-flash-preview (170 cas)

| Mesure | k | WF | WP | Singletons | Part ≤ 2 | Boucle | Xor | Parallèle | Séquence | Total ops | Ops / modèle | Tailles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Modèle unique | 1 | 1.000 | 0.204 | 0 | 0.000 | 7 | 15 | 2 | 6 | 30 | 30.0 | 170 |
| Agg(C) | 2 | 1.000 | 0.207 | 1 | 0.006 | 8 | 16 | 2 | 9 | 35 | 17.5 | 169/1 |
| Agg(C) | 3 | 1.000 | 0.209 | 1 | 0.018 | 16 | 23 | 5 | 13 | 57 | 19.0 | 167/2/1 |
| Agg(C) | 4 | 1.000 | 0.248 | 1 | 0.018 | 28 | 42 | 16 | 18 | 104 | 26.0 | 126/41/2/1 |
| Agg(C) | 5 | 1.000 | 0.251 | 2 | 0.024 | 31 | 42 | 16 | 19 | 108 | 21.6 | 126/40/2/1/1 |
| Agg(C) | 6 | 0.999 | 0.250 | 2 | 0.024 | 35 | 48 | 18 | 25 | 126 | 21.0 | 118/40/8/2/1/1 |
| Agg(C) | 8 | 0.999 | 0.236 | 3 | 0.029 | 47 | 59 | 21 | 33 | 160 | 20.0 | 77/41/39/8/2/1/1/1 |
| Agg(C) | 10 | 0.999 | 0.237 | 4 | 0.035 | 49 | 66 | 25 | 39 | 179 | 17.9 | 40/39/39/38/8/2/1/1/1/1 |
| Agg(J) | 2 | 1.000 | 0.203 | 0 | 0.000 | 15 | 25 | 4 | 13 | 57 | 28.5 | 156/14 |
| Agg(J) | 3 | 1.000 | 0.204 | 0 | 0.000 | 26 | 37 | 9 | 21 | 93 | 31.0 | 156/11/3 |
| Agg(J) | 4 | 0.999 | 0.219 | 0 | 0.000 | 32 | 52 | 16 | 24 | 124 | 31.0 | 136/20/11/3 |
| Agg(J) | 5 | 0.999 | 0.221 | 1 | 0.018 | 38 | 51 | 17 | 26 | 132 | 26.4 | 136/20/11/2/1 |
| Agg(J) | 6 | 0.999 | 0.224 | 1 | 0.018 | 42 | 52 | 18 | 31 | 143 | 23.8 | 136/20/7/4/2/1 |
| Agg(J) | 8 | 0.998 | 0.230 | 3 | 0.029 | 49 | 51 | 20 | 34 | 154 | 19.3 | 135/20/6/4/2/1/1/1 |
| Agg(J) | 10 | 0.997 | 0.244 | 5 | 0.029 | 60 | 55 | 26 | 36 | 177 | 17.7 | 126/20/9/6/4/1/1/1/1/1 |

### 5.2 gemini-3-pro-preview (174 cas)

| Mesure | k | WF | WP | Singletons | Part ≤ 2 | Boucle | Xor | Parallèle | Séquence | Total ops | Ops / modèle | Tailles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Modèle unique | 1 | 1.000 | 0.240 | 0 | 0.000 | 7 | 14 | 3 | 5 | 29 | 29.0 | 174 |
| Agg(C) | 2 | 1.000 | 0.259 | 0 | 0.000 | 10 | 17 | 3 | 7 | 37 | 18.5 | 165/9 |
| Agg(C) | 3 | 1.000 | 0.256 | 0 | 0.000 | 15 | 28 | 6 | 13 | 62 | 20.7 | 150/15/9 |
| Agg(C) | 4 | 1.000 | 0.413 | 0 | 0.000 | 16 | 31 | 7 | 14 | 68 | 17.0 | 101/49/15/9 |
| Agg(C) | 5 | 1.000 | 0.431 | 0 | 0.000 | 20 | 36 | 9 | 17 | 82 | 16.4 | 79/49/22/15/9 |
| Agg(C) | 6 | 1.000 | 0.437 | 0 | 0.000 | 20 | 36 | 9 | 18 | 83 | 13.8 | 79/49/22/15/6/3 |
| Agg(C) | 8 | 1.000 | 0.454 | 0 | 0.011 | 26 | 37 | 12 | 24 | 99 | 12.4 | 79/49/20/11/6/4/3/2 |
| Agg(C) | 10 | 1.000 | 0.462 | 0 | 0.023 | 36 | 40 | 13 | 28 | 117 | 11.7 | 73/49/18/11/6/6/4/3/2/2 |
| Agg(J) | 2 | 1.000 | 0.241 | 1 | 0.006 | 11 | 13 | 4 | 5 | 33 | 16.5 | 173/1 |
| Agg(J) | 3 | 1.000 | 0.271 | 1 | 0.017 | 16 | 19 | 7 | 8 | 50 | 16.7 | 171/2/1 |
| Agg(J) | 4 | 1.000 | 0.267 | 1 | 0.017 | 19 | 22 | 8 | 11 | 60 | 15.0 | 160/11/2/1 |
| Agg(J) | 5 | 1.000 | 0.278 | 2 | 0.023 | 22 | 22 | 9 | 12 | 65 | 13.0 | 160/10/2/1/1 |
| Agg(J) | 6 | 1.000 | 0.280 | 2 | 0.034 | 27 | 24 | 10 | 15 | 76 | 12.7 | 158/10/2/2/1/1 |
| Agg(J) | 8 | 1.000 | 0.284 | 3 | 0.052 | 34 | 25 | 12 | 19 | 90 | 11.3 | 155/10/2/2/2/1/1/1 |
| Agg(J) | 10 | 1.000 | 0.315 | 3 | 0.063 | 42 | 26 | 14 | 22 | 104 | 10.4 | 148/10/5/2/2/2/2/1/1/1 |

### 5.3 mistral-large-latest (172 cas)

| Mesure | k | WF | WP | Singletons | Part ≤ 2 | Boucle | Xor | Parallèle | Séquence | Total ops | Ops / modèle | Tailles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Modèle unique | 1 | 1.000 | 0.342 | 0 | 0.000 | 8 | 16 | 4 | 6 | 34 | 34.0 | 172 |
| Agg(C) | 2 | 1.000 | 0.360 | 0 | 0.000 | 8 | 18 | 4 | 10 | 40 | 20.0 | 161/11 |
| Agg(C) | 3 | 1.000 | 0.384 | 0 | 0.000 | 10 | 21 | 5 | 13 | 49 | 16.3 | 155/11/6 |
| Agg(C) | 4 | 1.000 | 0.392 | 0 | 0.000 | 14 | 26 | 6 | 15 | 61 | 15.3 | 112/43/11/6 |
| Agg(C) | 5 | 1.000 | 0.433 | 1 | 0.006 | 16 | 26 | 5 | 17 | 64 | 12.8 | 111/43/11/6/1 |
| Agg(C) | 6 | 1.000 | 0.452 | 1 | 0.006 | 19 | 30 | 6 | 20 | 75 | 12.5 | 100/43/11/11/6/1 |
| Agg(C) | 8 | 1.000 | 0.453 | 3 | 0.017 | 23 | 27 | 6 | 19 | 75 | 9.4 | 99/43/11/10/6/1/1/1 |
| Agg(C) | 10 | 1.000 | 0.491 | 4 | 0.023 | 26 | 26 | 7 | 19 | 78 | 7.8 | 88/43/11/11/10/5/1/1/1/1 |
| Agg(J) | 2 | 1.000 | 0.374 | 0 | 0.000 | 8 | 17 | 4 | 9 | 38 | 19.0 | 159/13 |
| Agg(J) | 3 | 1.000 | 0.377 | 1 | 0.006 | 10 | 17 | 4 | 11 | 42 | 14.0 | 158/13/1 |
| Agg(J) | 4 | 1.000 | 0.478 | 1 | 0.006 | 16 | 21 | 6 | 13 | 56 | 14.0 | 143/15/13/1 |
| Agg(J) | 5 | 1.000 | 0.405 | 2 | 0.012 | 16 | 22 | 5 | 14 | 57 | 11.4 | 142/15/13/1/1 |
| Agg(J) | 6 | 1.000 | 0.420 | 3 | 0.017 | 17 | 23 | 4 | 15 | 59 | 9.8 | 142/14/13/1/1/1 |
| Agg(J) | 8 | 1.000 | 0.425 | 4 | 0.023 | 20 | 25 | 4 | 20 | 69 | 8.6 | 141/13/11/3/1/1/1/1 |
| Agg(J) | 10 | 1.000 | 0.451 | 5 | 0.029 | 25 | 25 | 4 | 23 | 77 | 7.7 | 130/13/11/10/3/1/1/1/1/1 |

### 5.4 cog_agent (1000 cas)

| Mesure | k | WF | WP | Singletons | Part ≤ 2 | Boucle | Xor | Parallèle | Séquence | Total ops | Ops / modèle | Tailles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Modèle unique | 1 | 1.000 | 0.073 | 0 | 0.000 | 17 | 21 | 4 | 1 | 43 | 43.0 | 1000 |
| Agg(C) | 2 | 1.000 | 0.074 | 1 | 0.001 | 17 | 21 | 4 | 2 | 44 | 22.0 | 999/1 |
| Agg(C) | 3 | 1.000 | 0.077 | 1 | 0.001 | 27 | 39 | 10 | 7 | 83 | 27.7 | 951/48/1 |
| Agg(C) | 4 | 1.000 | 0.078 | 1 | 0.003 | 32 | 45 | 12 | 11 | 100 | 25.0 | 949/48/2/1 |
| Agg(C) | 5 | 1.000 | 0.078 | 2 | 0.004 | 40 | 46 | 13 | 13 | 112 | 22.4 | 948/48/2/1/1 |
| Agg(C) | 6 | 1.000 | 0.078 | 2 | 0.006 | 43 | 52 | 15 | 17 | 127 | 21.2 | 948/46/2/2/1/1 |
| Agg(C) | 8 | 1.000 | 0.080 | 2 | 0.006 | 62 | 79 | 23 | 25 | 189 | 23.6 | 773/175/42/4/2/2/1/1 |
| Agg(C) | 10 | 1.000 | 0.080 | 2 | 0.006 | 86 | 118 | 32 | 36 | 272 | 27.2 | 737/121/54/42/36/4/2/2/1/1 |
| Agg(J) | 2 | 1.000 | 0.073 | 1 | 0.001 | 22 | 26 | 6 | 4 | 58 | 29.0 | 999/1 |
| Agg(J) | 3 | 1.000 | 0.073 | 1 | 0.001 | 27 | 39 | 8 | 9 | 83 | 27.7 | 992/7/1 |
| Agg(J) | 4 | 1.000 | 0.073 | 1 | 0.003 | 35 | 48 | 11 | 15 | 109 | 27.2 | 990/7/2/1 |
| Agg(J) | 5 | 1.000 | 0.073 | 2 | 0.004 | 41 | 57 | 13 | 19 | 130 | 26.0 | 989/7/2/1/1 |
| Agg(J) | 6 | 1.000 | 0.075 | 2 | 0.004 | 49 | 71 | 16 | 26 | 162 | 27.0 | 880/109/7/2/1/1 |
| Agg(J) | 8 | 1.000 | 0.075 | 5 | 0.005 | 54 | 72 | 16 | 27 | 169 | 21.1 | 880/108/7/1/1/1/1/1 |
| Agg(J) | 10 | 1.000 | 0.077 | 5 | 0.007 | 72 | 118 | 34 | 40 | 264 | 26.4 | 630/250/108/5/2/1/1/1/1/1 |

La fitness de chaque cluster COG vaut exactement 1 (`results/clusters.csv`), d'où WF = 1 pour toutes les valeurs
de k. Avec 3 décimales, les WP d'Agg(J1,J2,Jg) pour k = 2 à 5 s'affichent comme la précision du modèle unique ;
les valeurs exactes sont en section 7.

## 6. Comparaison des deux mesures

### 6.1 À k fixé (WP ; la mesure dont la WP est la plus élevée est indiquée)

| Journal | k=2 | k=3 | k=4 | k=5 | k=6 | k=8 | k=10 |
|---|---|---|---|---|---|---|---|
| gemini-3-flash-preview | C 0.207 / J 0.203 : C | C 0.209 / J 0.204 : C | C 0.248 / J 0.219 : C | C 0.251 / J 0.221 : C | C 0.250 / J 0.224 : C | C 0.236 / J 0.230 : C | C 0.237 / J 0.244 : J |
| gemini-3-pro-preview | C 0.259 / J 0.241 : C | C 0.256 / J 0.271 : J | C 0.413 / J 0.267 : C | C 0.431 / J 0.278 : C | C 0.437 / J 0.280 : C | C 0.454 / J 0.284 : C | C 0.462 / J 0.315 : C |
| mistral-large-latest | C 0.360 / J 0.374 : J | C 0.384 / J 0.377 : C | C 0.392 / J 0.478 : J | C 0.433 / J 0.405 : C | C 0.452 / J 0.420 : C | C 0.453 / J 0.425 : C | C 0.491 / J 0.451 : C |
| cog_agent | C 0.074 / J 0.073 : C | C 0.077 / J 0.073 : C | C 0.078 / J 0.073 : C | C 0.078 / J 0.073 : C | C 0.078 / J 0.075 : C | C 0.080 / J 0.075 : C | C 0.080 / J 0.077 : C |

C = Agg(C1,C2,Cg), J = Agg(J1,J2,Jg). Sur les 28 couples (journal, k), Agg(C1,C2,Cg) a la WP la plus élevée dans
24 cas, Agg(J1,J2,Jg) dans 4 cas (tous sur les journaux Copilot ; 17 contre 4 sur les 21 couples Copilot, 7 contre
0 sur cog_agent). Les WF des deux mesures sont comprises entre 0.997 et 1.000 ; sur cog_agent, elles valent 1 pour
toutes les valeurs de k.

### 6.2 Sur l'ensemble des k

| Journal | Mesure | WP moyenne | WP min | WP max | WF min | Nb k WP > autre mesure | Ops / modèle moyen | Nb k ops / modèle < unique |
|---|---|---|---|---|---|---|---|---|
| gemini-3-flash-preview | Agg(C1,C2,Cg) | 0.234 | 0.207 | 0.251 | 0.999 | 6 / 7 | 20.4 | 7 / 7 |
| gemini-3-flash-preview | Agg(J1,J2,Jg) | 0.221 | 0.203 | 0.244 | 0.997 | 1 / 7 | 25.4 | 5 / 7 |
| gemini-3-pro-preview | Agg(C1,C2,Cg) | 0.387 | 0.256 | 0.462 | 1.000 | 6 / 7 | 15.8 | 7 / 7 |
| gemini-3-pro-preview | Agg(J1,J2,Jg) | 0.277 | 0.241 | 0.315 | 1.000 | 1 / 7 | 13.6 | 7 / 7 |
| mistral-large-latest | Agg(C1,C2,Cg) | 0.423 | 0.360 | 0.491 | 1.000 | 5 / 7 | 13.4 | 7 / 7 |
| mistral-large-latest | Agg(J1,J2,Jg) | 0.419 | 0.374 | 0.478 | 1.000 | 2 / 7 | 12.1 | 7 / 7 |
| cog_agent | Agg(C1,C2,Cg) | 0.078 | 0.074 | 0.080 | 1.000 | 7 / 7 | 24.2 | 7 / 7 |
| cog_agent | Agg(J1,J2,Jg) | 0.074 | 0.073 | 0.077 | 1.000 | 0 / 7 | 26.3 | 7 / 7 |

- Nombre de singletons, cumulé sur les 7 valeurs de k : Agg(C1,C2,Cg) 14 (gemini-3-flash), 0 (gemini-3-pro),
  9 (mistral), 11 (cog_agent) ; Agg(J1,J2,Jg) 10 (gemini-3-flash), 13 (gemini-3-pro), 16 (mistral),
  17 (cog_agent).
- La part maximale des cas dans des clusters de taille ≤ 2 est de 0.063 (gemini-3-pro, Agg(J1,J2,Jg), k=10).
  Sur cog_agent, elle est de 0.007 (Agg(J1,J2,Jg), k=10).

## 7. Comparaison au modèle unique

- WP : pour Agg(C1,C2,Cg), la WP est supérieure à la précision du modèle unique pour les 7 valeurs de k sur les
  4 journaux. Pour Agg(J1,J2,Jg), c'est le cas pour 7 valeurs de k sur gemini-3-pro, mistral et cog_agent et pour 5
  sur gemini-3-flash (k=2 : 0.203 contre 0.204 ; k=3 : 0.2042 contre 0.2044).
- Sur cog_agent, les écarts sont faibles. Précision du modèle unique : 0.07267. WP d'Agg(J1,J2,Jg) : 0.07270
  (k=2), 0.07274 (k=3), 0.07283 (k=4), 0.07287 (k=5), 0.07466 (k=6), 0.07526 (k=8), 0.07747 (k=10). WP
  d'Agg(C1,C2,Cg) : 0.07359 (k=2), 0.07744 (k=3), 0.07753 (k=4), 0.07772 (k=5), 0.07827 (k=6), 0.08030 (k=8),
  0.08025 (k=10).
- Écart de WP maximal avec le modèle unique : +0.047 (gemini-3-flash, Agg(C), k=5), +0.222 (gemini-3-pro, Agg(C),
  k=10), +0.149 (mistral, Agg(C), k=10), +0.008 (cog_agent, Agg(C), k=8). Pour Agg(J1,J2,Jg) : +0.039, +0.075,
  +0.136 (mistral, k=4), +0.005 (cog_agent, k=10).
- WF : l'écart maximal avec le modèle unique est de -0.003 (gemini-3-flash, Agg(J1,J2,Jg), k=10). Sur cog_agent,
  la WF vaut 1 pour toutes les valeurs de k, comme la fitness du modèle unique.
- Opérateurs : le nombre moyen d'opérateurs par modèle de cluster est inférieur à celui du modèle unique pour
  toutes les valeurs de k, sauf pour gemini-3-flash avec Agg(J1,J2,Jg) à k=3 et k=4 (31.0 contre 30). Sur
  cog_agent, il est compris entre 21.2 et 27.7 pour Agg(C1,C2,Cg) et entre 21.1 et 29.0 pour Agg(J1,J2,Jg),
  contre 43 pour le modèle unique.
  Le nombre total d'opérateurs, cumulé sur les k modèles, est supérieur à celui du modèle unique pour toutes les
  valeurs de k et les deux mesures (par exemple mistral, k=2 : 40 et 38 contre 34 ; cog_agent, k=2 : 44 et 58
  contre 43).
- Sur cog_agent, chaque clustering contient un cluster de 630 à 999 cas (colonne Tailles de la section 5.4). Les
  modèles des clusters de 880 cas ou plus ont 43 opérateurs, comme le modèle unique, et une précision comprise
  entre 0.071 et 0.073 (`results/clusters.csv`).

## 8. Écarts constatés et limites techniques

**Écarts avec les documents**

- Les deux versions de la fiche sujet (`Clement_Adande_Trace_Clustering_2026-2027.pdf` et `...-2.pdf`) sont
  identiques octet pour octet.
- La fiche sujet mentionne 2 à 3 journaux ; 4 journaux sont fournis et annoncés dans le diaporama.
- Le README des journaux Copilot mentionne des fichiers XES qui ne sont pas fournis ; seuls les CSV ont été utilisés.
- Aucun écart entre les statistiques recalculées et le tableau de la diapositive 8 (section 3).

**Code des auteurs**

- Le code n'est publié que sous forme de notebooks. Les définitions de fonctions sont extraites et exécutées sans
  modification (`src/tcsm/similarity.py`).
- Deux implémentations existent dans le dépôt. `FormalComparison.ipynb` reproduit le tableau 8 mais ne calcule
  aucune caractéristique de parallélisme. `Evaluation_PO.ipynb` et `Evaluation_Wabo.ipynb` (journaux réels de
  l'article) ajoutent une détection du parallélisme, qui dépend de l'ensemble des 2-grammes et 3-grammes de tout
  le journal, et ne reproduisent pas le tableau 8 (section 2). Dans ces notebooks, la fonction
  `common_ancestors` modifie la liste d'adjacence en place. Les expériences utilisent `FormalComparison.ipynb`.
- Le code des auteurs construit les n-grammes par concaténation de chaînes ; les activités sont donc codées par un
  caractère unique (lettres ASCII), comme dans les notebooks des journaux réels.
- La comparaison paire à paire est vectorisée (écart maximal 3.3e-16 avec les fonctions des auteurs).

**Comportement observé**

- Sur mistral-large-latest avec Agg(J1,J2,Jg), la WP passe de 0.478 (k=4) à 0.405 (k=5) alors que le seul
  changement est le détachement d'un cas du cluster de 143 cas : la précision du modèle de ce cluster passe de
  0.450 (143 cas) à 0.359 (142 cas) (`results/clusters.csv`). Le calcul relancé deux fois donne les mêmes valeurs.
- Les clusters d'un seul cas (90 lignes de `clusters.csv`, dont 28 pour cog_agent, doublons entre valeurs de k
  compris) ont une fitness de 1 et une précision comprise entre 0.094 et 1 (entre 0.18 et 1 sur les journaux
  Copilot).

**Limites techniques**

- La précision par token-based replay du modèle unique COG a pris 3 710 s (environ 62 min) sur la première
  machine, avec environ 2 Go de mémoire et un passage en swap ; découverte 5.7 s, fitness 21.3 s. Le README des
  journaux annonce environ 15 min.
- Le clustering COG demande 36 sous-journaux distincts totalisant 11 857 cas, dont 12 de plus de 600 cas. Le temps
  est dominé par la précision par token-based replay et n'est pas proportionnel au nombre de cas. Les résultats
  sont mis en cache par ensemble de cas (`results/cache/`, non versionné), ce qui a permis de reprendre le calcul
  après chaque interruption. Le temps de calcul cumulé des 36 sous-journaux est d'environ 6,1 h.
- Déroulement du calcul COG, sur deux machines :
  - première machine (Linux 7.3.4, Fedora 43, glibc 2.42, 5,8 Go de RAM, un seul processus de calcul) : une
    première exécution a été interrompue à la fin d'une session de travail sans avoir terminé de sous-journal ; la
    relance a calculé les 24 sous-journaux de 250 cas ou moins et 3 sous-journaux de 999, 999 et 992 cas (de 2 524
    à 2 888 s chacun selon `runtime_s` de `clusters.csv`), soit 2,65 h de calcul cumulé, avant l'arrêt de la
    machine ;
  - seconde machine (Linux 6.19.10, Fedora 44, glibc 2.43, 16 Go de RAM, 3 processus en parallèle) : contrôle de
    reproductibilité préalable (23 tests, tableau 8, statistiques et modèles uniques des journaux Copilot, matrices
    COG, partitions hiérarchiques retrouvant les 28 ensembles de cas déjà calculés : valeurs identiques), puis
    calcul des 9 sous-journaux restants (990, 989, 951, 949, 948, 880, 773, 737 et 630 cas), de 623 à 1 728 s
    chacun, soit 3,45 h de calcul cumulé en 4 200 s (70 min) de temps réel (journal
    `results/logs/cog_cluster_20261208_1335.log`, non versionné). Mémoire observée : environ 3 Go au maximum par
    processus de calcul (mesure système, non enregistrée dans `results/`).
- Les deux machines utilisent Python 3.14.10 et les mêmes versions de bibliothèques ; `results/environment.txt`
  décrit la seconde. Les temps COG de `runtime_s` (`summary.csv`, `clusters.csv`) mélangent donc deux machines,
  et une partie a été mesurée avec 3 processus simultanés : ils ne sont pas comparables entre eux.

## 9. Questions ouvertes pour l'encadrant

1. Pour les traces d'agents, faut-il utiliser la version des mesures sans parallélisme (`FormalComparison`, qui
   reproduit le tableau 8) ou celle avec parallélisme (`Evaluation_PO`, utilisée pour les journaux réels de
   l'article) ? Les journaux Copilot contiennent des appels d'outils parallèles (`parallel_batch_id`).
2. Pour les journaux Copilot, l'ordre retenu à l'intérieur d'un lot parallèle est celui d'`event_index`, que le
   README qualifie d'arbitraire. Cet ordre est-il acceptable pour des mesures sensibles à l'ordre (2-grammes, graphe) ?
