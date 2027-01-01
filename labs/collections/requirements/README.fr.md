# `requirements.yml` : des collections depuis Git, épinglées par commit

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo.

## 🧠 Rappel

🔗 [**`requirements.yml` complet**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/)

Un projet Ansible déclare ses collections dans un fichier `requirements.yml`.
Pour chaque collection, il dit **d'où elle vient** (le champ `type`) et **quelle
version exacte** installer (le champ `version`).

Sans `type`, `ansible-galaxy` télécharge la collection sur le serveur Galaxy
public. Ce lab ne l'utilise jamais : Galaxy a subi un incident de sécurité en
décembre 2026, et rien ne garantit le contenu qu'il sert
([le billet](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).
Chaque collection vient ici du dépôt Git de son éditeur, épinglée sur un
**commit**. Un commit désigne un contenu précis : si un seul fichier change, son
identifiant change aussi. Un tag, lui, peut être déplacé sur un autre commit.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Trouver le commit qui correspond à une version publiée.
2. Déclarer une collection en `type: git`, épinglée sur ce commit.
3. Installer avec `--no-deps` et déclarer vous-même les dépendances.
4. Ajouter une collection en cours de développement avec `type: dir`.
5. Installer les collections dans le projet et dire à Ansible où les chercher.

## 🔧 Préparation

Les exercices se font dans un dossier de travail, sur votre poste :

```bash
mkdir -p ~/demo-requirements && cd ~/demo-requirements
export ANSIBLE_COLLECTIONS_PATH=$PWD/collections
```

La variable `ANSIBLE_COLLECTIONS_PATH` dit à Ansible de chercher les
collections dans `collections/`, et nulle part ailleurs. Sans elle,
`ansible-galaxy` avertit que le dossier d'installation n'est pas dans ses
chemins, et `ansible-galaxy collection list` mélange vos collections avec celles
du home.

## 📚 Exercice 1 : où `ansible-galaxy` va chercher par défaut

`ansible-config dump` affiche tous les réglages. Rangez sa sortie dans un
fichier, puis cherchez-y les lignes du serveur :

```bash
ansible-config dump > config.txt
grep GALAXY_SERVER config.txt
```

```text
GALAXY_SERVER(default) = https://galaxy.ansible.com
GALAXY_SERVER_LIST(default) = None
GALAXY_SERVER_TIMEOUT(default) = 60
GALAXY_SERVERS:
```

`(default)` signale une valeur que personne n'a changée.

Une entrée sans `type` part donc sur Galaxy public :

```yaml
collections:
  - name: community.crypto      # nom seul : téléchargé sur Galaxy
    version: "3.3.0"
```

**À vous.** Sans lancer d'installation, répondez : une version `3.3.0` déclarée
de cette façon garantit-elle que vous recevrez les mêmes fichiers dans un mois ?
Qui décide du contenu de l'archive servie ?

<details><summary>Réponse</summary>

Non. Le numéro `3.3.0` désigne ce que le serveur sert sous ce nom, et c'est le
serveur qui décide du contenu de l'archive. Rien dans le fichier ne fixe les
fichiers reçus. Un commit, lui, désigne un contenu précis : c'est l'objet de la
suite.

</details>

## 📚 Exercice 2 : trouver le commit d'une version

Une version publiée correspond à un tag dans le dépôt Git de la collection.
`git ls-remote` lit les tags sans rien cloner :

```bash
git ls-remote https://github.com/ansible-collections/community.crypto.git 'refs/tags/3.3.0*'
```

```text
45fd444894397da3773ce68cc0820f87cfa47d13	refs/tags/3.3.0
15c73c6b721fb577184c44b233bf565a8dd718f1	refs/tags/3.3.0^{}
```

Le tag `3.3.0` est un tag **annoté** : c'est un objet Git à part, qui pointe sur
un commit. La ligne `^{}` donne ce commit. C'est elle qu'on retient :
`15c73c6b…`.

**À vous.** Cherchez le commit de la version `8.5.0` d'`ansible.netcommon`. Son
tag s'appelle `v8.5.0`, avec un `v`. Combien de lignes obtenez-vous, et
pourquoi ?

<details><summary>Réponse</summary>

Une seule ligne :

```text
0636cc712d0e970ecf0a1ae3d8100bf00b02a14c	refs/tags/v8.5.0
```

Ce tag est **léger** : il pointe directement sur le commit, sans objet
intermédiaire. Il n'y a donc pas de ligne `^{}`.

</details>

## 📚 Exercice 3 : une première collection depuis Git

Créez `requirements.yml` :

```yaml
---
collections:
  # community.crypto 3.3.0
  - name: https://github.com/ansible-collections/community.crypto.git
    type: git
    version: 15c73c6b721fb577184c44b233bf565a8dd718f1
```

Le champ `version` reçoit le commit complet, en 40 caractères. Le commentaire
garde la version lisible pour un humain.

```bash
ansible-galaxy collection install -r requirements.yml -p collections --no-deps
ansible-galaxy collection list
```

```text
# /home/<vous>/demo-requirements/collections/ansible_collections
Collection       Version
---------------- -------
community.crypto 3.3.0
```

`ansible-galaxy` a cloné le dépôt, s'est placé sur le commit, puis a installé la
collection dans `collections/ansible_collections/`.

**À vous.** Relancez la même commande `install`. La collection est-elle
réinstallée ? Regardez les lignes `Cloning into` et `was installed
successfully`.

<details><summary>Réponse</summary>

Oui : une source Git est clonée et réinstallée à chaque passage. `ansible-galaxy`
ne compare pas le commit demandé à ce qui est déjà sur le disque. Dans un
playbook, il faudra donc un `creates:` pour que la tâche ne refasse pas le
travail.

</details>

**À vous.** Écrivez `installer.yml`, un playbook qui lance cette installation
seulement si la collection n'est pas encore là :

```yaml
---
- name: Installer les collections du projet
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Installer depuis requirements.yml
      ansible.builtin.command:
        cmd: ansible-galaxy collection install -r requirements.yml -p collections --no-deps
        creates: collections/ansible_collections/community/crypto
```

Supprimez `collections/`, puis lancez-le deux fois de suite avec
`ansible-playbook -i localhost, -c local installer.yml`. Que dit la ligne
`PLAY RECAP` à chaque passage ?

<details><summary>Réponse</summary>

```text
localhost                  : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

```text
localhost                  : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Au second passage, le dossier nommé par `creates:` existe : la commande n'est
pas lancée, et la tâche ne change rien. Contrepartie : changer le commit dans
`requirements.yml` ne réinstalle rien tant que ce dossier existe.

</details>

## 📚 Exercice 4 : les dépendances, à la main

Ajoutez `ansible.netcommon` à la liste, avec le commit trouvé à l'exercice 2 :

```yaml
  # ansible.netcommon 8.5.0
  - name: https://github.com/ansible-collections/ansible.netcommon.git
    type: git
    version: 0636cc712d0e970ecf0a1ae3d8100bf00b02a14c
```

Installez avec `--no-deps`, puis lisez les dépendances qu'elle déclare :

```bash
ansible-galaxy collection install -r requirements.yml -p collections --no-deps
grep -A2 '"dependencies"' collections/ansible_collections/ansible/netcommon/MANIFEST.json
```

```text
  "dependencies": {
   "ansible.utils": ">=3.0.0"
  },
```

`ansible.netcommon` a besoin d'`ansible.utils`. Sans `--no-deps`,
`ansible-galaxy` irait chercher `ansible.utils` **sur Galaxy**, même si toutes
les entrées du fichier sont en Git. `--no-deps` l'en empêche : rien n'est
installé qui ne soit pas écrit dans `requirements.yml`. En échange, c'est à vous
de déclarer les dépendances.

**À vous.** Trouvez le commit de la version `6.0.2` d'`ansible.utils` (tag
`v6.0.2`), ajoutez l'entrée, réinstallez, et vérifiez que
`ansible-galaxy collection list` affiche bien trois collections.

<details><summary>Sortie attendue</summary>

```text
Collection        Version
----------------- -------
ansible.netcommon 8.5.0
ansible.utils     6.0.2
community.crypto  3.3.0
```

</details>

## 📚 Exercice 5 : une collection en cours de développement

Une collection que votre équipe écrit n'est publiée nulle part. On la déclare par
son dossier, avec `type: dir`. Créez-en une :

```bash
ansible-galaxy collection init demo.notes --init-path dev
```

```text
- Collection demo.notes was created successfully
```

**À vous.** Ajoutez une entrée `type: dir` qui pointe sur `dev/demo/notes`,
réinstallez, et vérifiez que `demo.notes 1.0.0` apparaît dans la liste.

<details><summary>Réponse</summary>

```yaml
  # Collection en cours de développement, sur le disque
  - name: dev/demo/notes
    type: dir
```

L'installation affiche un avertissement :

```text
[WARNING]: demo.notes:1.0.0 does not have requires_ansible metadata.
```

Le squelette ne déclare pas les versions d'Ansible qu'il supporte. C'est le
champ `requires_ansible` de `meta/runtime.yml` qui le dit.

</details>

Une source `type: dir` n'est pas épinglée : elle installe ce qui est sur le
disque au moment de la commande. Elle sert pendant le développement. Dans un
projet livré, la collection passe dans son propre dépôt Git et s'épingle par
commit, comme les autres.

## 📚 Exercice 6 : où Ansible cherche les collections

```bash
ansible-doc -t module community.crypto.openssh_keypair > doc.txt
head -3 doc.txt
```

La première ligne donne le chemin du module : il est sous
`collections/ansible_collections/`, dans votre dossier.

**À vous.** Relancez la même commande avec
`ANSIBLE_COLLECTIONS_PATH=/nulle-part` devant. Que se passe-t-il ?

<details><summary>Réponse</summary>

```text
[WARNING]: community.crypto.openssh_keypair was not found
```

La collection est toujours sur le disque, mais Ansible ne cherche que dans les
chemins qu'on lui donne. Dans un projet, on écrit ce chemin dans `ansible.cfg` :

```ini
[defaults]
collections_path = ./collections
```

</details>

## 🧹 Nettoyage

```bash
cd ~ && rm -rf ~/demo-requirements
unset ANSIBLE_COLLECTIONS_PATH
```

## 🔍 Observations à noter

- Une entrée sans `type` est téléchargée sur Galaxy public.
- `type: git` + un commit complet dans `version` : le contenu installé est fixé.
- Pour un tag annoté, le commit est sur la ligne `^{}` de `git ls-remote`.
- `--no-deps` : rien n'est installé qui ne soit écrit dans `requirements.yml`.
  Les dépendances se lisent dans `MANIFEST.json` et se déclarent à la main.
- Une source Git est réinstallée à chaque passage.
- `type: dir` installe l'état du disque : pour le développement seulement.
- `-p` installe dans le projet, `ANSIBLE_COLLECTIONS_PATH` ou
  `collections_path` dit à Ansible où chercher.

## 🤔 Questions de réflexion

1. Un tag Git peut être déplacé par le propriétaire du dépôt. Qu'est-ce que
   l'épinglage par commit protège, et qu'est-ce qu'il ne protège pas ?
2. Une nouvelle version de `ansible.netcommon` exige `ansible.utils >= 7`.
   Que se passe-t-il si vous changez seulement le commit de `netcommon` ?
3. Comment mettre à jour les commits épinglés sans les chercher à la main ?
   (Indice : Renovate sait suivre des dépendances Git.)

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) : écrire un
`requirements.yml` sans aucune source Galaxy, l'installer depuis un playbook, et
déposer la liste des collections installées sur `db1.lab`.

## 💡 Pour aller plus loin

- Créer votre propre collection (init, structure, `galaxy.yml`).
- Tester une collection en CI sur plusieurs versions d'ansible-core.

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint --profile production labs/collections/requirements/challenge/solution.yml
```
