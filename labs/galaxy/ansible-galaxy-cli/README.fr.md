# `ansible-galaxy` : créer, construire et installer sans Galaxy

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Pré-requis : Ansible installé. Pas besoin des VMs (lab purement local).

## 🧠 Rappel

🔗 [**ansible-galaxy CLI**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-galaxy-cli/)

`ansible-galaxy` gère les rôles et les collections, avec deux familles de
sous-commandes : `ansible-galaxy role …` et `ansible-galaxy collection …`.
Certaines travaillent sur le disque (créer, construire, installer une archive,
lister). D'autres parlent à un serveur Galaxy (installer par nom, chercher,
publier).

Ce lab n'utilise que les premières. Le serveur Galaxy public a subi un incident
de sécurité en décembre 2026, et rien ne garantit le contenu qu'il sert
([le billet](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)) :
rien n'y est téléchargé.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Repérer les sous-commandes qui parlent à un serveur.
2. Créer le squelette d'un rôle et d'une collection (`init`).
3. Construire l'archive d'une collection (`build`).
4. Installer une collection depuis son archive, sans serveur.
5. Lister ce qui est installé et contrôler qu'aucun fichier n'a changé
   (`verify --offline`).

## 🔧 Préparation

Les exercices se font dans un dossier de travail, sur votre poste :

```bash
mkdir -p ~/demo-galaxy && cd ~/demo-galaxy
ansible-galaxy --version
```

## 📚 Exercice 1 : les deux familles de sous-commandes

```bash
ansible-galaxy role --help
ansible-galaxy collection --help
```

Extrait de la seconde :

```text
    download         Download collections and their dependencies as a tarball
                     for an offline install.
    init             Initialize new collection with the base structure of a
                     collection.
    build            Build an Ansible collection artifact that can be
                     published to Ansible Galaxy.
    publish          Publish a collection artifact to Ansible Galaxy.
    install          Install collection(s) from file(s), URL(s) or Ansible
                     Galaxy
    list             Show the name and version of each collection installed in
                     the collections_path.
    verify           Compare checksums with the collection(s) found on the
                     server and the installed copy. This does not verify
                     dependencies.
```

**À vous.** Dans les deux listes, repérez les sous-commandes qui ont besoin
d'un serveur Galaxy. Lesquelles peuvent s'en passer selon ce qu'on leur donne ?

<details><summary>Réponse</summary>

- Toujours un serveur : `role search`, `role info`, `role import`,
  `role setup`, `role delete` et `collection publish`.
- Jamais : `init`, `build`, `list` et `role remove`.
- Selon l'argument : `install` et `collection download` (un nom part sur le
  serveur, un fichier, une URL ou un dépôt Git non), et `collection verify`
  (sans serveur avec `--offline`).

</details>

## 📚 Exercice 2 : le squelette d'un rôle

```bash
ansible-galaxy role init mon_role --init-path roles
ls roles/mon_role
```

```text
- Role mon_role was created successfully
```

```text
defaults
files
handlers
meta
README.md
tasks
templates
tests
vars
```

`--init-path` choisit le dossier parent. Sans lui, le rôle est créé dans le
dossier courant.

**À vous.** Ouvrez `roles/mon_role/meta/main.yml`. Quelle ligne déclare les
dépendances du rôle, et que vaut-elle ?

<details><summary>Réponse</summary>

`dependencies: []` : aucune. C'est cette liste qu'un rôle remplit quand il en
exige d'autres, et que `--no-deps` empêche d'aller chercher sur Galaxy.

</details>

## 📚 Exercice 3 : le squelette d'une collection

```bash
ansible-galaxy collection init monorg.outils --init-path collections
ls collections/monorg/outils
```

```text
docs
galaxy.yml
meta
plugins
README.md
roles
```

Le nom s'écrit `<namespace>.<nom>`, et le dossier suit le même découpage :
`collections/monorg/outils/`. `galaxy.yml` décrit la collection :

```bash
grep -E '^(namespace|name|version|readme|dependencies):' collections/monorg/outils/galaxy.yml
```

```text
namespace: monorg
name: outils
version: 1.0.0
readme: README.md
dependencies: {}
```

## 📚 Exercice 4 : construire l'archive

```bash
ansible-galaxy collection build collections/monorg/outils --output-path dist
```

```text
Created collection for monorg.outils at /home/<vous>/demo-galaxy/dist/monorg-outils-1.0.0.tar.gz
```

Le nom de l'archive vient de `galaxy.yml` : `<namespace>-<nom>-<version>.tar.gz`.

**À vous.** Passez la version à `1.1.0` dans `galaxy.yml`, reconstruisez, puis
relancez exactement la même commande une seconde fois. Que se passe-t-il ?

<details><summary>Réponse</summary>

Le premier build crée `monorg-outils-1.1.0.tar.gz` à côté de la 1.0.0. Le
second échoue avec le code 1 :

```text
[ERROR]: The file '/home/<vous>/demo-galaxy/dist/monorg-outils-1.1.0.tar.gz' already exists. You can use --force to re-create the collection artifact.
```

Une archive publiée ne se reconstruit pas sous le même numéro sans le dire :
on change la version, ou on force en connaissance de cause.

</details>

## 📚 Exercice 5 : installer depuis l'archive

```bash
ansible-galaxy collection install dist/monorg-outils-1.1.0.tar.gz -p installees --no-deps
ansible-galaxy collection list -p installees
```

```text
monorg.outils:1.1.0 was installed successfully
```

```text
Collection    Version
------------- -------
monorg.outils 1.1.0
```

Avec un chemin de fichier, `install` ne parle à aucun serveur. `--no-deps`
garantit qu'il n'ira pas en chercher pour une dépendance déclarée dans
`galaxy.yml`.

L'installation affiche aussi deux avertissements. Le premier dit que
`installees/` n'est pas un chemin où Ansible cherche les collections. Le second
dit que la collection ne déclare pas `requires_ansible`.

**À vous.** Listez `installees/ansible_collections/monorg/outils/`. Quels
fichiers n'étaient pas dans la source, à l'exercice 3 ?

<details><summary>Réponse</summary>

`FILES.json` et `MANIFEST.json`. `build` les a ajoutés à l'archive.
`FILES.json` porte l'empreinte SHA-256 de chaque fichier, et `MANIFEST.json`
celle de `FILES.json`.

</details>

## 📚 Exercice 6 : vérifier qu'aucun fichier n'a changé

```bash
ansible-galaxy collection verify --offline monorg.outils -p installees
```

```text
Successfully verified that checksums for 'monorg.outils:1.1.0' are internally consistent with its manifest.
```

`--offline` compare les fichiers installés aux empreintes de `FILES.json`, sans
serveur.

**À vous.** Ajoutez une ligne au `README.md` de la collection installée, puis
relancez `verify`. Que dit-il, et avec quel code de retour ? Remettez ensuite la
collection en état.

<details><summary>Réponse</summary>

```text
Collection monorg.outils contains modified content in the following files:
    README.md
```

Code de retour 1. Pour revenir à l'état de l'archive, réinstallez avec
`--force` : `verify` redevient bon.

`verify --offline` prouve que les fichiers correspondent au manifeste installé
avec eux. Il ne prouve pas que ce manifeste est celui de l'auteur : quelqu'un
qui modifie un fichier et recalcule `FILES.json` et `MANIFEST.json` passe le
contrôle.

</details>

## 📚 Exercice 7 : publier

`ansible-galaxy collection publish <archive>` envoie l'archive à un serveur :
`--server` (ou `-s`) le désigne, `--api-key` (ou `--token`) porte la clé
d'accès. Sans `--server`, c'est le serveur Galaxy public. Ce lab ne publie
rien. Une équipe qui partage ses collections les publie sur son propre serveur
(un Automation Hub ou un Galaxy NG interne), ou les tire de son dépôt Git
(voir le lab `collections/requirements`).

## 🧹 Nettoyage

```bash
cd ~ && rm -rf ~/demo-galaxy
```

## 🔍 Observations à noter

- `init`, `build`, `list` et `role remove` ne parlent à aucun serveur.
- `install` parle au serveur pour un **nom**, pas pour un fichier, une URL ou un
  dépôt Git. `--no-deps` l'empêche d'y chercher les dépendances.
- `--init-path`, `--output-path` et `-p` choisissent où chaque commande écrit.
- L'archive s'appelle `<namespace>-<nom>-<version>.tar.gz`, et `build` refuse
  d'écraser une archive existante sans `--force`.
- `verify --offline` contrôle les fichiers installés contre `FILES.json`, pas
  contre l'auteur.

## 🤔 Questions de réflexion

1. Votre CI construit une collection à chaque commit, sans changer la version
   dans `galaxy.yml`. Que se passe-t-il au second build dans le même dossier ?
   Qu'est-ce que `--force` cacherait ?
2. Un collègue installe une collection par son nom « parce que c'est plus
   court ». Qu'est-ce qui décide alors du contenu installé ?
3. `verify --offline` passe au vert. Qu'est-ce que vous savez, et qu'est-ce que
   vous ne savez pas ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint labs/galaxy/ansible-galaxy-cli/
```
