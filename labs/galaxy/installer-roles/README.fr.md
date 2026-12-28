# `requirements.yml` : installer des rôles depuis Git, au commit

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Pré-requis : Ansible installé et un accès à GitHub. Pas besoin des VMs (lab
> purement local).

## 🧠 Rappel

🔗 [**Installer des rôles via requirements.yml**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/)

Un projet Ansible déclare les rôles et les collections dont il dépend dans un
fichier `requirements.yml`, avec deux listes : `roles:` et `collections:`.

Un rôle déclaré par son seul nom (`geerlingguy.firewall`) est téléchargé sur le
serveur Galaxy public. Ce lab ne l'utilise jamais : Galaxy a subi un incident de
sécurité en décembre 2026, et rien ne garantit le contenu qu'il sert
([le billet](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).
Chaque rôle vient ici du dépôt Git de son auteur, épinglé sur un **commit**.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Déclarer un rôle depuis Git : `src`, `scm`, `name` et `version`.
2. Lire sur le disque le commit d'un rôle installé.
3. Changer le commit d'un rôle déjà installé.
4. Installer sans aller chercher de dépendance sur Galaxy (`--no-deps`).
5. Installer un fichier qui porte des rôles et des collections.

## 🔧 Préparation

Les exercices se font dans un dossier de travail, sur votre poste :

```bash
mkdir -p ~/demo-roles && cd ~/demo-roles
export ANSIBLE_ROLES_PATH=$PWD/roles
export ANSIBLE_COLLECTIONS_PATH=$PWD/collections
```

Ces deux variables disent à Ansible où chercher les rôles et les collections,
et `ansible-galaxy install` y installe quand on ne lui donne pas d'autre
chemin.

## 📚 Exercice 1 : ce qui part sur Galaxy

```yaml
roles:
  - name: geerlingguy.firewall
    version: 2.8.0
```

Cette entrée n'a pas de `src:`. `ansible-galaxy` cherche donc
`geerlingguy.firewall` sur le serveur Galaxy, et télécharge l'archive que ce
serveur lui donne pour la version `2.8.0`.

**À vous.** Sans rien installer : qui décide du contenu de cette archive ? Que
vérifiez-vous, de votre côté, avant de l'exécuter sur vos serveurs avec
`become: true` ?

<details><summary>Réponse</summary>

Le serveur Galaxy décide, et pour une même version il peut servir une archive
différente d'un jour à l'autre : rien dans le fichier ne fixe son contenu. De
votre côté, vous ne pouvez contrôler que ce que vous avez épinglé. D'où la
suite du lab : une source Git, au commit, que vous lisez avant de l'installer.

</details>

## 📚 Exercice 2 : trouver le commit d'une version

Les rôles de geerlingguy vivent dans des dépôts nommés `ansible-role-<nom>`.
`git ls-remote` lit un tag sans rien cloner :

```bash
git ls-remote https://github.com/geerlingguy/ansible-role-firewall.git 'refs/tags/2.8.0*'
```

```text
39abac594b4540d6aa36ccf0d59f0623441c6e40	refs/tags/2.8.0
```

Une seule ligne : le tag pointe directement sur le commit `39abac59…`.

**À vous.** Trouvez le commit de la version `3.1.2` du rôle `pip`
(dépôt `ansible-role-pip`).

<details><summary>Réponse</summary>

```text
efe631ae41bb42864b9e1516e15e09c9a6f6e58e	refs/tags/3.1.2
```

</details>

## 📚 Exercice 3 : un rôle depuis Git

Créez `requirements.yml` :

```yaml
---
roles:
  # geerlingguy.firewall 2.8.0
  - name: geerlingguy.firewall
    src: https://github.com/geerlingguy/ansible-role-firewall.git
    scm: git
    version: 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

| Champ | Rôle |
| --- | --- |
| `src` | l'URL du dépôt Git |
| `scm: git` | cloner avec Git |
| `name` | le nom du dossier installé, celui que les playbooks appellent |
| `version` | le commit complet, en 40 caractères |

```bash
ansible-galaxy role install -r requirements.yml -p roles --no-deps
ansible-galaxy role list
```

```text
- extracting geerlingguy.firewall to /home/<vous>/demo-roles/roles/geerlingguy.firewall
- geerlingguy.firewall (39abac594b4540d6aa36ccf0d59f0623441c6e40) was installed successfully
```

```text
# /home/<vous>/demo-roles/roles
- geerlingguy.firewall, 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

Le commit installé est aussi écrit dans le rôle :

```bash
cat roles/geerlingguy.firewall/meta/.galaxy_install_info
```

```text
install_date: "..."
version: 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

**À vous.** Dans un second fichier `sans-nom.yml`, déclarez le rôle `pip` au
commit trouvé à l'exercice 2, **sans** la ligne `name:`. Installez-le avec
`-p essai`, puis listez `essai/`. Sous quel nom un playbook devrait-il
l'appeler ?

<details><summary>Réponse</summary>

```text
- extracting ansible-role-pip to /home/<vous>/demo-roles/essai/ansible-role-pip
```

Sans `name:`, le dossier prend le nom du dépôt : `ansible-role-pip`. Un
playbook devrait écrire `role: ansible-role-pip`. Avec
`name: geerlingguy.pip`, le dossier et l'appel deviennent `geerlingguy.pip`.

</details>

## 📚 Exercice 4 : à quoi sert `scm: git`

**À vous.** Retirez la ligne `scm: git` de votre entrée `pip`, et réinstallez
dans `essai2/`. Que se passe-t-il ?

<details><summary>Réponse</summary>

L'installation réussit quand même. Pour une URL `http` sur `github.com`,
ansible-core ajoute `git+` de lui-même et clone le dépôt. Cette règle ne vaut
**que pour github.com** : sur un GitLab d'entreprise ou un autre serveur, une
URL sans `scm: git` est traitée comme une archive à télécharger, et
l'installation échoue avec le code 1. Par exemple, avec un dépôt de gitlab.com :

```text
- downloading role from https://gitlab.com/<groupe>/<dépôt>.git
[WARNING]: - demo.gitlab was NOT installed successfully: the downloaded file does not appear to be a valid tar archive.
```

Écrivez donc toujours `scm: git` : le fichier marche quel que soit l'hébergeur.

</details>

## 📚 Exercice 5 : changer le commit d'un rôle installé

Passez `geerlingguy.firewall` à la version `2.7.0`, commit
`404faf0f87d673161544baa0d2623295d33737be` (pensez aussi au commentaire), puis
relancez l'installation de l'exercice 3.

```text
[WARNING]: - geerlingguy.firewall (39abac594b4540d6aa36ccf0d59f0623441c6e40) is already installed - use --force to change version to 404faf0f87d673161544baa0d2623295d33737be
```

La commande rend le code 0, mais le disque n'a pas changé : le rôle est encore
au commit `39abac59…`.

**À vous.** Relancez avec `--force`, puis vérifiez le commit installé avec
`ansible-galaxy role list`.

<details><summary>Réponse</summary>

```text
- changing role geerlingguy.firewall from 39abac594b4540d6aa36ccf0d59f0623441c6e40 to 404faf0f87d673161544baa0d2623295d33737be
```

```text
- geerlingguy.firewall, 404faf0f87d673161544baa0d2623295d33737be
```

Un script de CI qui ne regarde que le code de retour ne voit pas que l'ancien
rôle est resté. Après un changement de commit, contrôlez ce qui est installé.

</details>

## 📚 Exercice 6 : les dépendances d'un rôle

Un rôle déclare ses dépendances dans `meta/main.yml` :

```bash
grep -A2 '^dependencies' roles/geerlingguy.firewall/meta/main.yml
```

```text
dependencies: []
galaxy_info:
```

Ce rôle n'en a pas. Quand un rôle en déclare par leur nom, par exemple
`dependencies: [acme.base]`, `ansible-galaxy` va chercher `acme.base`
**sur Galaxy**, même si le rôle lui-même vient de Git. `--no-deps` l'en
empêche : rien n'est installé qui ne soit écrit dans `requirements.yml`.

**À vous.** Pourquoi faut-il quand même lire `meta/main.yml` de chaque rôle
avant d'installer avec `--no-deps` ?

<details><summary>Réponse</summary>

`--no-deps` n'installe pas les dépendances, mais le rôle en a toujours besoin
pour fonctionner. Une dépendance déclarée et absente fait échouer le playbook
avant sa première tâche, avec le code 1 :
`[ERROR]: The role 'acme.base' was not found in: …`. Il faut donc la repérer dans `meta/main.yml`, l'auditer, puis
l'ajouter vous-même à `requirements.yml`, depuis Git, au commit.

</details>

## 📚 Exercice 7 : un fichier, deux listes

Ajoutez une collection à la fin de `requirements.yml` :

```yaml
collections:
  # community.crypto 3.3.0
  - name: https://github.com/ansible-collections/community.crypto.git
    type: git
    version: 15c73c6b721fb577184c44b233bf565a8dd718f1
```

`ansible-galaxy install` (sans `role` ni `collection`) traite les deux listes.
Essayez-le d'abord avec un chemin :

```bash
ansible-galaxy install -r requirements.yml -p roles --no-deps
```

```text
[WARNING]: The requirements file '/home/<vous>/demo-roles/requirements.yml' contains collections which will be ignored. To install these collections run 'ansible-galaxy collection install -r' or to install both at the same time run 'ansible-galaxy install -r' without a custom install path
```

Avec `-p`, seuls les rôles sont installés : la collection est ignorée, et la
commande rend 0.

**À vous.** Relancez sans `-p`. Où vont les rôles, où va la collection ?
Vérifiez avec `ansible-galaxy role list` et `ansible-galaxy collection list`.

<details><summary>Réponse</summary>

Sans `-p`, les rôles vont dans le premier chemin de `ANSIBLE_ROLES_PATH` et les
collections dans le premier chemin de `ANSIBLE_COLLECTIONS_PATH` :

```text
# /home/<vous>/demo-roles/collections/ansible_collections
Collection       Version
---------------- -------
community.crypto 3.3.0
```

Pour installer chaque liste dans un dossier choisi, il faut deux commandes :
`ansible-galaxy role install -p …` et `ansible-galaxy collection install -p …`,
sur le même fichier.

</details>

## 🧹 Nettoyage

```bash
cd ~ && rm -rf ~/demo-roles
unset ANSIBLE_ROLES_PATH ANSIBLE_COLLECTIONS_PATH
```

## 🔍 Observations à noter

- Un rôle sans `src:` est téléchargé sur Galaxy.
- Un rôle depuis Git : `src` (URL), `scm: git`, `name`, `version` = commit.
- Sans `name:`, le dossier prend le nom du dépôt.
- `meta/.galaxy_install_info` et `ansible-galaxy role list` donnent le commit
  installé.
- Un rôle déjà installé n'est pas remplacé sans `--force`, et la commande rend
  quand même 0.
- `--no-deps` : aucune dépendance de `meta/main.yml` n'est cherchée sur Galaxy.
- `ansible-galaxy install -p` ignore la liste `collections:`.

## 🤔 Questions de réflexion

1. Votre CI installe les rôles avec `ansible-galaxy role install -r …` à chaque
   build, dans un dossier qui n'est pas vidé. Que se passe-t-il le jour où
   quelqu'un change un commit dans `requirements.yml` ?
2. Vendoriser les rôles (les committer dans le dépôt du projet) ou les
   réinstaller à chaque build : qu'est-ce que chaque choix protège ?
3. Un rôle interne vit sur le GitLab de l'entreprise. Qu'écrivez-vous dans
   `src:` et `scm:` ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint labs/galaxy/installer-roles/
```
