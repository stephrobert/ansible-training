# Un audit supply-chain tombe sur votre projet

## La situation

L'équipe sécurité passe au crible tous les dépôts d'automatisation : le serveur
Galaxy public a subi un incident de sécurité, et rien ne garantit le contenu
qu'il sert. La question posée au vôtre
est courte : pour chaque collection installée, d'où vient-elle, et quel contenu
exact avez-vous reçu ? Aujourd'hui, certaines viennent de Galaxy, et une autre
est clonée depuis une branche Git qui bouge.

Votre mission, depuis votre poste :

1. Déclarer dans un seul manifeste toutes les collections du projet, **sans
   aucune source Galaxy** : des dépôts Git, plus au moins une autre nature de
   source (`dir`, `file` ou `url`), chacune avec son `type` explicite.
2. **Épingler chaque source Git sur un commit complet** (40 caractères
   hexadécimaux). Un tag peut être déplacé, une branche bouge : seul le commit
   désigne un contenu fixe.
3. Installer avec **`--no-deps`**, pour qu'aucune dépendance ne soit cherchée
   sur Galaxy, et déclarer vous-même les dépendances des collections choisies.
4. Les installer dans un **chemin local au projet** plutôt que dans le home, et
   prouver sur **db1.lab** ce qui a réellement été installé.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/

## 🎯 Challenge : `requirements.yml` sans Galaxy

### ✅ Objectif

Écrire `labs/collections/requirements/challenge/requirements.yml` et
`challenge/solution.yml`. Le playbook installe les collections dans
`labs/collections/requirements/local_collections/`, puis dépose la liste des
collections installées sur `db1.lab`.

| Élément | Valeur attendue |
| --- | --- |
| Hôte cible | `db1.lab` |
| Fichier produit | `/tmp/lab94-collections.txt` |
| Permissions | `0644`, owner `root` |
| Collections installées | **au moins 3** |
| Sources | `type: git` + une autre (`dir`, `file` ou `url`), **aucune** Galaxy |
| Épinglage | `version:` = commit complet pour chaque source Git |
| Installation | `ansible-galaxy collection install ... --no-deps` |
| Second passage | aucun changement |

### 🧩 Bloqué ?

```bash
dsoxlab hint collections-requirements
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

```bash
ansible-playbook labs/collections/requirements/challenge/solution.yml
```

### 🧪 Validation automatisée

```bash
pytest -v labs/collections/requirements/challenge/tests/
```

Les tests vérifient :

- le fichier sur `db1.lab`, son mode, son propriétaire, et au moins 3 collections
  au format `namespace.nom` ;
- qu'aucune entrée de `requirements.yml` ne vient de Galaxy, qu'il y a une
  source Git et une autre nature de source, et que chaque source Git est
  épinglée sur un commit ;
- que l'installation passe `--no-deps` et a bien rempli `local_collections/` ;
- que chaque dépendance déclarée par une collection installée est installée
  elle aussi ;
- qu'un second passage du playbook ne change rien.

### 🧹 Reset

```bash
dsoxlab clean collections-requirements
```

### 💡 Pour aller plus loin

- **Renovate** sait suivre des dépendances Git et proposer le nouveau commit à
  chaque version publiée.
- **`ansible-lint --profile production`** : zéro avertissement attendu.
