# Transfert vers l'autre PC

Contenu de ce dossier :

| Élément | Rôle |
|---|---|
| `PROMPT.md` | prompt à coller dans la nouvelle session Claude Code |
| `MISSION.md` | mission d'origine (copie fidèle), lue par la nouvelle session |
| `CONTEXTE_REPRISE.md` | état du projet, décisions, reste à faire, pièges, liste de ce qui a été produit |
| `compare_csv.py` | contrôle de reproductibilité (comparaison avec les CSV commités) |
| `data/` | copie de `data/` (non versionné) : journaux et PDF de contexte |
| `cache_cog_agent/` | 28 modèles COG déjà calculés (non versionnés) |
| `trace-clustering.bundle` | tout l'historique Git du dépôt (pour cloner sans push) |
| `InfoSysTraceSim.bundle` | code des auteurs (sous-module), si l'autre PC n'a pas accès à GitHub |

## Étapes

1. Copier tout le dossier `handoff/` sur l'autre PC (clé USB, réseau...).

2. Récupérer le dépôt, au choix :
   - **avec push** : sur ce PC `git push`, puis sur l'autre PC
     `git clone --recurse-submodules https://gitlab.univ-lr.fr/cleroule/trace-clustering.git` ;
   - **sans push** (depuis le bundle) :
     ```bash
     git clone handoff/trace-clustering.bundle trace-clustering
     cd trace-clustering
     git remote set-url origin https://gitlab.univ-lr.fr/cleroule/trace-clustering.git
     git submodule update --init          # récupère le code des auteurs depuis GitHub
     ```
     Sans accès à GitHub, remplacer la dernière commande par :
     ```bash
     git config submodule.third_party/InfoSysTraceSim.url /chemin/absolu/vers/handoff/InfoSysTraceSim.bundle
     git -c protocol.file.allow=always submodule update --init
     ```

3. Copier le dossier `handoff/` à la racine du dépôt cloné (il est dans le `.gitignore`).

4. Installer Python 3.14 s'il n'y est pas (même version que sur ce PC, pour que les modèles soient identiques).
   Sous Windows, travailler de préférence dans WSL2.

5. Ouvrir Claude Code à la racine du dépôt et coller le contenu de `handoff/PROMPT.md`.

La nouvelle session se charge du reste : environnement virtuel, copie de `data/` et du cache, contrôle de
reproductibilité, calcul COG restant, finalisation de RESULTS.md, récapitulatif.
