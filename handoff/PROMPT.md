Reprise d'un travail en cours sur ce dépôt (première session Claude Code sur un autre PC). Réponds en français.

Lis d'abord en entier `handoff/MISSION.md` : c'est la mission d'origine, toujours en vigueur (règles, périmètre,
interdits, points d'arrêt, aucun tiret cadratin dans les fichiers écrits, aucun push). Lis ensuite
`handoff/CONTEXTE_REPRISE.md` : état du projet, décisions déjà validées avec moi, ce qui reste à faire, pièges
rencontrés. Les phases 0 à 4 sont terminées : ne les refais pas et ne me redemande pas de « go ».

Ta tâche :

1. Mise en place sur cette machine : vérifie que Python 3.14 est disponible ; crée `.venv`, installe
   `requirements.txt` puis `pip install -e .` ; vérifie que le sous-module `third_party/InfoSysTraceSim` est au
   commit `29b46510e2ba0dfa0450440afbe4703c79feb932` ; copie `handoff/data/` vers `data/` si `data/` est absent, et
   `handoff/cache_cog_agent/*.json` vers `results/cache/cog_agent/`. Ne modifie ensuite rien dans `data/`.
2. Fais le contrôle de reproductibilité de la section 5 de `handoff/CONTEXTE_REPRISE.md`. En cas de différence de
   valeur, arrête-toi et préviens-moi avant toute autre chose.
3. Donne-moi la RAM libre et le `--n-jobs` que tu proposes (environ 2,5 Go par processus sur les gros ensembles
   COG, en gardant de la marge pour mon éditeur), puis lance la fin du clustering COG, détaché de la session
   (`setsid nohup`), avec un journal dans `results/logs/`. Je connais la durée (9 ensembles de 630 à 990 cas, environ
   45 min chacun par processus) et j'ai déjà accepté de tout calculer.
4. Quand le calcul est terminé : vérifie `results/summary.csv` (15 lignes COG, `n_clusters == k`), les figures et
   `results/tables.md` pour COG, complète `RESULTS.md` comme décrit en section 3.2 du contexte en vérifiant chaque
   chiffre dans `results/`, mets à jour le README si besoin, puis fais un commit atomique en anglais (pas de push).
5. Donne-moi le récapitulatif final demandé dans la mission (section 7) : ce qui a été fait, où sont les résultats,
   écarts et points ouverts (dont la question pour l'encadrant sur la version du code des auteurs), et la liste
   factuelle de ce qui a été produit, en reprenant la section 6 du contexte et en y ajoutant ce que tu as produit.
