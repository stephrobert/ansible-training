# Versionner et publier un rôle : SemVer, tags Git, Galaxy

> 💡 Pré-requis : Ansible installé, `git` installé et configuré
> (`user.name`, `user.email`). Pas besoin de VM.

## 🧠 Rappel

🔗 [**Versionner et publier un rôle Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/versionner-publier/)

Publier un rôle, c'est promettre à ses utilisateurs que le numéro de version
dit quelque chose. Quatre pièces tiennent cette promesse :

- un numéro **SemVer** `MAJEUR.MINEUR.CORRECTIF` ;
- un **`CHANGELOG.md`** qui dit ce qui a changé à chaque version ;
- un **tag Git annoté** `vX.Y.Z` posé sur le commit publié ;
- pour une collection, un **`galaxy.yml`** dont la version est celle du tag,
  puisque c'est elle qui nomme l'archive.

## 🎯 Objectifs

À la fin de ce cours, vous saurez :

1. Choisir le chiffre à augmenter selon la nature du changement.
2. Écrire un `CHANGELOG.md` au format Keep a Changelog.
3. Poser un tag annoté et le distinguer d'un tag léger.
4. Créer une collection, y mettre un rôle, aligner sa version et construire son archive.
5. Écrire un script de release qui se rejoue sans erreur.
6. Épingler un rôle par son tag chez le consommateur.

## 🔧 Préparation

```bash
git --version
ansible-galaxy --version
```

Tout se passe dans un dossier `essai/`, depuis le dossier du lab :

```bash
cd labs/galaxy/versionner-publier
mkdir essai
cd essai
```

Les exercices portent sur un rôle `horloge` et une collection `demo.outils`,
distincts du rôle `webserver` et de la collection `acme.webstack` du
challenge.

## 📚 Exercice 1 : quel chiffre augmenter

| Chiffre | Quand | Exemple |
| --- | --- | --- |
| MAJEUR (1.4.2 → 2.0.0) | un utilisateur doit modifier son code pour monter de version | une variable renommée ou supprimée |
| MINEUR (1.4.2 → 1.5.0) | ajout compatible : l'ancien code marche sans changement | une nouvelle variable, avec un défaut qui garde l'ancien comportement |
| CORRECTIF (1.4.2 → 1.4.3) | correction sans changement de ce que le rôle accepte | un handler qui se déclenchait deux fois |

Quand le MINEUR augmente, le CORRECTIF repart à 0. Quand le MAJEUR augmente,
les deux autres repartent à 0.

**À vous :** le rôle est en 1.4.2. Donnez la version suivante pour chaque
changement, seul :

1. Le rôle accepte une nouvelle variable `horloge_serveurs`, vide par défaut.
2. La variable `horloge_tz` est renommée `horloge_fuseau`.
3. Le template n'écrivait pas la dernière ligne du fichier de configuration.
4. La plateforme Debian 11 n'est plus prise en charge.

Réponses : 1.5.0, 2.0.0, 1.4.3, 2.0.0. Retirer une plateforme casse les
utilisateurs qui s'en servent, c'est donc une majeure.

## 📚 Exercice 2 : un dépôt et son CHANGELOG

Créez un dépôt Git et un rôle dedans :

```bash
git init depot
cd depot
ansible-galaxy role init horloge
```

```text
- Role horloge was created successfully
```

**À vous :** créez `CHANGELOG.md` à la racine du dépôt, au format
[Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) :

- un titre `# Changelog` ;
- deux versions, la plus récente en premier : `## [0.2.0] - <date>` puis
  `## [0.1.0] - <date>` ;
- sous chaque version, des sections `### Added`, `### Changed` ou
  `### Fixed`, avec une ligne par changement. Mettez au moins un `### Added`
  et un `### Fixed` dans la 0.2.0.

Commitez :

```bash
git add .
git commit -m "horloge 0.2.0"
git log --oneline
```

Un lecteur qui monte de 0.1.0 à 0.2.0 lit les sections de la 0.2.0 et sait
s'il doit changer quelque chose chez lui.

## 📚 Exercice 3 : tag léger, tag annoté

Posez d'abord un tag léger et regardez ce qu'il est :

```bash
git tag v0.1.0
git cat-file -t v0.1.0
```

```text
commit
```

Un tag léger n'est qu'un nom posé sur un commit : ni auteur, ni date, ni
message. Retirez-le :

```bash
git tag -d v0.1.0
```

**À vous :** posez un tag annoté `v0.2.0`, avec `-a` et un message par `-m`.
Puis vérifiez :

```bash
git cat-file -t v0.2.0
git show --no-patch v0.2.0
```

`git cat-file` répond `tag` : c'est un objet à part, qui porte son auteur,
sa date et son message.

```text
tag v0.2.0
Tagger: Apprenant <apprenant@example.com>
Date:   ...

horloge 0.2.0 : fuseau configurable
```

Un tag ne se pose qu'une fois. Relancer la même commande donne :

```text
fatal: tag 'v0.2.0' already exists
```

## 📚 Exercice 4 : une collection et son archive

Une collection se publie sous forme d'archive, construite à partir de son
`galaxy.yml`. Revenez dans `essai/` et créez-en une :

```bash
cd ..
ansible-galaxy collection init demo.outils
grep -E "^(namespace|name|version):" demo/outils/galaxy.yml
```

```text
namespace: demo
name: outils
version: 1.0.0
```

Construisez l'archive dans un dossier `dist/` :

```bash
ansible-galaxy collection build demo/outils --output-path dist
```

```text
Created collection for demo.outils at .../essai/dist/demo-outils-1.0.0.tar.gz
```

Le nom de l'archive vient de `namespace`, `name` et `version`. Elle dit
1.0.0, alors que votre tag dit 0.2.0.

**À vous :** mettez `version: 0.2.0` dans `demo/outils/galaxy.yml`, puis
reconstruisez. `dist/` contient maintenant `demo-outils-0.2.0.tar.gz`.

Relancez la même construction :

```text
[ERROR]: The file '.../essai/dist/demo-outils-0.2.0.tar.gz' already exists. You can use --force to re-create the collection artifact.
```

`--force` remplace l'archive. Une archive déjà publiée, elle, ne se remplace
pas : on publie une nouvelle version.

Regardez ce que contient l'archive :

```bash
tar tzf dist/demo-outils-0.2.0.tar.gz
```

```text
MANIFEST.json
FILES.json
meta/
meta/runtime.yml
roles/
docs/
plugins/
plugins/README.md
README.md
```

Le dossier `roles/` est vide : la collection ne publie encore aucun rôle.
Un rôle entre dans une collection quand on le copie dans son dossier
`roles/`.

**À vous :** copiez le rôle `horloge` du dépôt dans `demo/outils/roles/`,
reconstruisez avec `--force`, puis cherchez `horloge/tasks` dans la liste
que donne `tar tzf`. Vous devez voir `roles/horloge/tasks/main.yml`.

## 📚 Exercice 5 : un script de release rejouable

Le challenge demande un script qui refait toute la release. Un tel script
doit se rejouer : on le relance après chaque correction.

Copiez le CHANGELOG de l'exercice 2 comme modèle :

```bash
cp depot/CHANGELOG.md CHANGELOG.modele
```

Créez `release.sh` :

```bash
#!/usr/bin/env bash
set -euo pipefail
mkdir -p travail
git init -q travail/depot
cp CHANGELOG.modele travail/depot/CHANGELOG.md
git -C travail/depot add CHANGELOG.md
git -C travail/depot commit -q -m "release 0.2.0"
git -C travail/depot tag -a v0.2.0 -m "release 0.2.0"
echo "tag posé : $(git -C travail/depot describe)"
```

`set -euo pipefail` arrête le script à la première commande en échec, au
lieu de continuer sur un état faux. `git -C <dossier>` lance git dans ce
dossier sans `cd`.

Lancez-le deux fois :

```bash
bash release.sh
bash release.sh
```

Le premier lancement affiche `tag posé : v0.2.0`. Le second s'arrête, avec
`master` ou `main` selon votre configuration de Git :

```text
On branch master
nothing to commit, working tree clean
```

Le dépôt de la première fois est toujours là : rien à commiter, et le tag
existerait déjà.

**À vous :** ajoutez avant `mkdir -p travail` une ligne qui supprime
`travail/`. Relancez le script deux fois : les deux affichent
`tag posé : v0.2.0`.

## 📚 Exercice 6 : épingler un rôle par son tag

Un projet qui consomme votre rôle le déclare dans un `requirements.yml`.
Pour un rôle pris dans un dépôt Git, `version` est une référence Git : un
tag, une branche ou un commit.

Créez `requirements.yml` dans `essai/`, avec le chemin absolu de votre
dépôt (`pwd` le donne) :

```yaml
---
roles:
  - name: horloge
    src: git+file:///chemin/vers/essai/depot
    version: v0.2.0
```

```bash
ansible-galaxy role install -r requirements.yml -p roles_installes
```

```text
- extracting horloge to .../essai/roles_installes/horloge
- horloge (v0.2.0) was installed successfully
```

Remplacez maintenant `v0.2.0` par une plage, `">=0.1.0,<1.0.0"`, et
installez dans un autre dossier, `-p roles_installes2` :

```text
[WARNING]: - horloge was NOT installed successfully: - command /usr/bin/git checkout >=0.1.0,<1.0.0 failed in directory ... - error: pathspec '>=0.1.0,<1.0.0' did not match any file(s) known to git
```

Pour un rôle, `version` est passé tel quel à `git checkout` : une plage n'y
a pas de sens. Les plages de versions servent aux collections installées
depuis un serveur Galaxy, par exemple `version: ">=1.2.0,<2.0.0"` dans la
section `collections:`.

## 📤 Publier sur Galaxy

Publier demande un compte sur galaxy.ansible.com et une clé d'API, à
récupérer sur https://galaxy.ansible.com/ui/token. Ce cours ne publie rien,
mais voici les deux commandes :

- une collection : `ansible-galaxy collection publish dist/demo-outils-0.2.0.tar.gz --token <clé>` ;
- un rôle, importé depuis son dépôt GitHub :
  `ansible-galaxy role import --token <clé> <compte_github> <depot>`.

En CI, la clé vient d'un secret, jamais du dépôt. Le lab ci/gitlab montre
un job de publication qui ne tourne que sur un tag.

## 🧹 Nettoyage

```bash
cd ..
rm -rf essai
```

`rm -rf` et non `rm -r` : les fichiers internes de Git sont en lecture
seule, et `rm -r` demanderait une confirmation pour chacun.

## 🔍 Observations à noter

- Le chiffre qui augmente dit à l'utilisateur s'il doit changer son code.
- `git cat-file -t` distingue un tag annoté (`tag`) d'un tag léger
  (`commit`).
- L'archive d'une collection prend sa version dans `galaxy.yml`, pas dans
  le tag : c'est à vous de les aligner.
- Un script de release repart d'un dossier vide pour se rejouer.
- Un rôle s'épingle par une référence Git exacte, une collection peut
  s'épingler par une plage.

## 🤔 Questions

1. Votre tag dit `v1.3.0` et votre archive `acme-webstack-1.2.0.tar.gz`.
   Quel fichier avez-vous oublié de modifier ?
2. Un utilisateur épingle `version: v1.2.0` sur votre rôle. Vous publiez
   `v1.2.1`, qui corrige un bug. Que doit-il faire pour l'avoir ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md).

## 💡 Pour aller plus loin

- `PUBLISH.md`, à la racine du lab, reprend la procédure de publication.
- Une version de pré-publication s'écrit `1.3.0-rc.1` en SemVer.
