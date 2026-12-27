# Vous avez renommé une variable et cassé quatre équipes

## La situation

Votre rôle `webserver` est utilisé dans toute l'entreprise. À la dernière
release, vous avez renommé une variable d'entrée et livré ça en correctif.
Quatre projets ont cassé au run suivant. Ils n'avaient rien fait de mal : ils
épinglaient une plage de correctifs, parce qu'un correctif est censé être sans
risque. Le problème était dans le numéro de version.

Cette fois, la release se prépare proprement : un CHANGELOG qui dit ce qui
change, un tag annoté posé sur le bon commit, et une collection dont l'archive
porte la même version que le tag.

## 🎯 Challenge : un script de release rejouable

### ✅ Mission

Écrivez un script `challenge/solution.sh` qui fait toute la release dans
`challenge/work/`. Pytest supprime `challenge/work/`, lance votre script
depuis la racine du lab, puis contrôle le résultat avec Git et l'archive
construite. Tout reste local : aucun compte Galaxy n'est nécessaire.

| Ce que le script produit | Ce qui est contrôlé |
| --- | --- |
| `challenge/work/repo/` | un dépôt Git avec au moins un commit, qui suit `CHANGELOG.md` et le rôle `webserver` copié depuis `roles/` |
| `CHANGELOG.md` | au moins deux versions `## [X.Y.Z]`, la plus récente en premier, une section `### Added` et une section `### Changed` ou `### Fixed` |
| un tag `vX.Y.Z` | un tag **annoté**, dont la version est celle de la première entrée du CHANGELOG, posé sur un commit qui contient cette entrée |
| `challenge/work/dist/` | l'archive `acme-webstack-X.Y.Z.tar.gz` d'une collection `acme.webstack`, construite par `ansible-galaxy collection build`, à la version du tag, et qui contient le rôle `webserver` dans `roles/` |

Contraintes :

- `set -euo pipefail` en tête du script ;
- le script doit pouvoir se relancer : il repart d'un `challenge/work/` vide ;
- le contenu du CHANGELOG est le vôtre : pytest contrôle le format et les
  versions, pas le texte.

Si Git n'a pas d'identité configurée sur votre poste, le script peut la
poser dans le dépôt avec `git -C challenge/work/repo config user.name …` et
`user.email`.

### 🧩 Bloqué ?

```bash
dsoxlab hint galaxy-versionner-publier
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

Lancez d'abord votre script, puis regardez ce qu'il a produit :

```bash
bash challenge/solution.sh
git -C challenge/work/repo tag -l
ls challenge/work/dist
```

Puis faites valider :

```bash
dsoxlab check galaxy-versionner-publier
```

### 🧹 Reset

```bash
dsoxlab clean galaxy-versionner-publier
```

### 💡 Pour aller plus loin

- `PUBLISH.md`, à la racine du lab, reprend la procédure de publication sur
  Galaxy et l'épinglage côté consommateur.
- Le lab ci/gitlab montre un job de publication qui ne tourne que sur un tag.
