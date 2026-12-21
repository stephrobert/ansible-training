# Lab 03a — Configuration Ansible (`ansible.cfg`, précédence, options critiques)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo (cf.
> [README racine](../../../README.md#-démarrage-rapide) pour les détails).

## 🧠 Rappel

🔗 [**Configuration Ansible : ansible.cfg, précédence, options critiques**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/ansible-config-fichier/)

Le fichier **`ansible.cfg`** fixe les réglages d'un projet Ansible : l'inventaire à utiliser, le compte SSH, le nombre de machines traitées en même temps (`forks`), l'affichage. Sans lui, Ansible applique ses valeurs par défaut, et vous devez répéter les mêmes options à chaque commande.

Plusieurs `ansible.cfg` peuvent exister sur un même poste. Ansible n'en lit **qu'un seul**, sans les fusionner. Ce lab vous apprend à écrire le vôtre et à vérifier que c'est bien lui qui est lu.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Comprendre** la précédence de chargement d'`ansible.cfg` (`ANSIBLE_CONFIG` env > `./ansible.cfg` > `~/.ansible.cfg` > `/etc/ansible/ansible.cfg`).
2. **Créer** un `ansible.cfg` projet avec les options essentielles (`inventory`, `remote_user`, `host_key_checking`, `forks`, `roles_path`, `collections_path`).
3. **Vérifier** la config active avec **`ansible-config dump --only-changed --type all`**.
4. **Surcharger** une option via **variable d'environnement** (`ANSIBLE_FORKS=20`).
5. **Activer** un callback (`ansible.posix.profile_tasks`) sans toucher à un playbook.
6. **Exécuter** une tâche sur votre poste et déposer son résultat sur un serveur.
7. **Distinguer** les options `[defaults]` vs `[ssh_connection]` vs `[privilege_escalation]`.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible all -m ansible.builtin.ping
```

## ⚙️ Arborescence cible

```text
labs/decouvrir/configuration-ansible/
├── README.md                       ← ce fichier (tuto guidé)
├── ansible.cfg                     ← (à créer en exo 2)
└── challenge/
    ├── README.md                   ← consigne du challenge
    └── tests/
        └── test_functional.py      ← tests lancés par dsoxlab check
```

Vous écrivez vous-même `ansible.cfg`, `lab.yml` et `challenge/solution.yml`.

## 📚 Exercice 1 — Précédence des fichiers `ansible.cfg`

Ansible cherche son fichier de configuration dans **cet ordre** (1er trouvé gagne) :

| Priorité | Source | Quand l'utiliser |
|----------|--------|------------------|
| 1 (max) | **`$ANSIBLE_CONFIG`** | Pointer vers un fichier custom (CI, test) |
| 2 | **`./ansible.cfg`** dans le répertoire courant | **Recommandé pour un projet** |
| 3 | **`~/.ansible.cfg`** | Préférences utilisateur globales |
| 4 (min) | **`/etc/ansible/ansible.cfg`** | Config système (rare) |

Vérifier quel fichier Ansible utilise actuellement :

```bash
ansible --version | grep "config file"
```

🔍 **Observation** : si vous lancez Ansible depuis un dossier qui contient un `ansible.cfg`, **c'est celui-ci qui est utilisé**, sauf si la variable `ANSIBLE_CONFIG` en désigne un autre. L'usage courant est de placer l'`ansible.cfg` du projet à la **racine du dépôt**.

## 📚 Exercice 2 — Créer un `ansible.cfg` projet

Créer `labs/decouvrir/configuration-ansible/ansible.cfg` :

```ini
[defaults]
inventory = ../../../inventory/hosts.yml
remote_user = ansible
host_key_checking = False
forks = 20
gathering = smart
fact_caching = jsonfile
fact_caching_connection = /tmp/ansible-fact-cache
fact_caching_timeout = 7200
callback_result_format = yaml
callbacks_enabled = ansible.posix.profile_tasks, ansible.posix.timer
retry_files_enabled = False
deprecation_warnings = False
roles_path = ./roles:~/.ansible/roles
collections_path = ./collections:~/.ansible/collections

[privilege_escalation]
become = True
become_method = sudo
become_user = root
become_ask_pass = False

[ssh_connection]
pipelining = True
ssh_args = -C -o ControlMaster=auto -o ControlPersist=60s
```

Placez-vous dans le dossier du lab et regardez quel fichier est lu :

```bash
cd labs/decouvrir/configuration-ansible/
ansible --version | grep "config file"
```

Si le chemin affiché est celui de la **racine du dépôt**, c'est que la variable `ANSIBLE_CONFIG` est définie. C'est le cas quand vous utilisez `mise` : le dépôt la définit pour vous. Elle passe avant le fichier du dossier courant. Retirez-la, puis vérifiez à nouveau :

```bash
unset ANSIBLE_CONFIG
ansible --version | grep "config file"
# → config file = .../labs/decouvrir/configuration-ansible/ansible.cfg
```

`mise` remet la variable dès que vous changez de dossier. Restez dans celui du lab pour les exercices suivants, ou refaites `unset ANSIBLE_CONFIG` en y revenant.

🔍 **Observation** : un `ansible.cfg` correct peut n'avoir **aucun effet**, parce qu'un autre passe avant. Vérifiez toujours la ligne `config file`.

Le fichier a trois sections : **`[defaults]`** (comportement général), **`[privilege_escalation]`** (sudo) et **`[ssh_connection]`** (connexion SSH). Une option écrite dans la mauvaise section est ignorée.

## 📚 Exercice 3 — Inspecter la config active

```bash
ansible-config dump --only-changed
```

Extrait de la sortie :

```text
CACHE_PLUGIN(/.../configuration-ansible/ansible.cfg) = jsonfile
CALLBACKS_ENABLED(/.../configuration-ansible/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
CONFIG_FILE() = /.../configuration-ansible/ansible.cfg
DEFAULT_BECOME(/.../configuration-ansible/ansible.cfg) = True
DEFAULT_FORKS(/.../configuration-ansible/ansible.cfg) = 20
DEFAULT_GATHERING(/.../configuration-ansible/ansible.cfg) = smart
DEFAULT_REMOTE_USER(/.../configuration-ansible/ansible.cfg) = ansible
HOST_KEY_CHECKING(/.../configuration-ansible/ansible.cfg) = False
```

🔍 **Observation** : chaque ligne donne l'option, **d'où vient sa valeur** (entre parenthèses), puis la valeur. **`--only-changed`** garde les options **définies quelque part** : dans un fichier ou dans une variable d'environnement. Il ne compare pas avec la valeur par défaut.

**À vous.** Remplacez `forks = 20` par `forks = 5`, qui est la valeur par défaut d'Ansible. Avant de relancer la commande, dites si la ligne `DEFAULT_FORKS` va disparaître. Elle reste, avec la valeur 5. Remettez `forks = 20`.

Les options des plugins, comme le format d'affichage, n'apparaissent pas dans cette sortie. Ajoutez `--type all` et cherchez `result_format` :

```bash
ansible-config dump --only-changed --type all | grep result_format
```

Enfin, faites une faute dans un nom d'option, par exemple `forkz = 20`, puis lancez :

```bash
ansible-config validate --type all
```

Ansible signale la clé inconnue. Sans cette commande, il l'ignore sans rien dire. Corrigez la faute et relancez : le message devient `All configurations seem valid!`. Gardez `--type all` : sans cette option, la commande refuse aussi des réglages corrects, comme `callback_result_format` ou la section `[ssh_connection]`, qui appartiennent à des plugins.

## 📚 Exercice 4 — Surcharger une option via variable d'env

```bash
# Sans surcharge : forks = 20 (défini dans ansible.cfg)
ansible-config dump --only-changed | grep FORKS

# Avec surcharge : forks = 50 pour cette commande
ANSIBLE_FORKS=50 ansible-config dump --only-changed | grep FORKS
# → DEFAULT_FORKS(env: ANSIBLE_FORKS) = 50
```

🔍 **Observation** : la **variable d'env** a une **précédence supérieure** au fichier `ansible.cfg`. Pratique pour **surcharger ponctuellement** sans modifier le fichier (CI, debug, test ad-hoc). La sortie de `ansible-config dump` montre la **source** entre parenthèses : `env: ANSIBLE_FORKS`, ou le chemin du fichier.

## 📚 Exercice 5 — Activer un callback (`profile_tasks`)

Créez `lab.yml` dans le dossier du lab :

```yaml
---
- name: Mesurer des tâches
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Attendre une seconde
      ansible.builtin.command: sleep 1
      changed_when: false
    - name: Attendre une demi-seconde
      ansible.builtin.command: sleep 0.5
      changed_when: false
    - name: Répondre
      ansible.builtin.ping:
```

Lancez-le :

```bash
ansible-playbook lab.yml
```

À la fin, la partie `TASKS RECAP` classe les tâches de la plus lente à la plus rapide :

```text
Attendre une seconde ---------------------------------------------------- 1.31s
Attendre une demi-seconde ----------------------------------------------- 0.69s
Répondre ---------------------------------------------------------------- 0.24s
```

🔍 **Observation** : le playbook n'a pas changé. La ligne **`callbacks_enabled`** de votre `ansible.cfg` suffit à mesurer chaque tâche. Un callback est un plugin qui réagit à ce que fait Ansible, ici pour chronométrer.

## 📚 Exercice 6 — À quoi sert `roles_path`

Un rôle est un dossier de tâches réutilisables. Créez-en un, et un playbook rangé dans un autre dossier :

```bash
mkdir -p roles/check_disk/tasks
mkdir playbooks
```

Fichier `roles/check_disk/tasks/main.yml` :

```yaml
---
- name: Mesurer l'espace disque
  ansible.builtin.command: df -h /
  register: disque
  changed_when: false

- name: Afficher l'espace disque
  ansible.builtin.debug:
    var: disque.stdout_lines
```

Fichier `playbooks/disque.yml` :

```yaml
---
- name: Contrôler le disque
  hosts: db1.lab
  gather_facts: false
  roles:
    - check_disk
```

Lancez :

```bash
ansible-playbook playbooks/disque.yml
```

Le rôle est trouvé. **À vous.** Mettez un `#` devant la ligne `roles_path` de votre `ansible.cfg` et relancez. Ansible échoue avec `the role 'check_disk' was not found in`, suivi des dossiers où il a cherché. Lisez cette liste, puis retirez le `#`.

🔍 **Observation** : Ansible cherche toujours dans le dossier `roles/` placé **à côté du playbook**. Ensuite, il suit `roles_path`, qui vaut par défaut `~/.ansible/roles`, `/usr/share/ansible/roles` puis `/etc/ansible/roles`. Ici, le playbook est dans `playbooks/` et le rôle ailleurs : il faut `roles_path` pour les relier. Un chemin relatif dans `ansible.cfg` part du dossier de ce fichier.

## 📚 Exercice 7 — Lire sur votre poste, écrire sur le serveur

Une tâche s'exécute sur les machines de `hosts:`. Parfois, vous voulez lire une information **sur votre poste** et la déposer sur un serveur. Remplacez le contenu de `lab.yml` :

```yaml
---
- name: Garder le nom de la machine
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire le nom de la machine
      ansible.builtin.command: hostname
      register: machine
      changed_when: false

    - name: Afficher le nom
      ansible.builtin.debug:
        msg: "{{ machine.stdout }}"
```

Lancez : le nom affiché est celui de db1.

**Étape 1.** Ajoutez deux lignes à la première tâche, au même niveau que `register:` :

```yaml
      delegate_to: localhost
      become: false
```

Relancez : le nom affiché est maintenant celui de **votre poste**. `delegate_to: localhost` y envoie la tâche. `become: false` évite de demander `sudo` sur votre poste : votre `ansible.cfg` l'active partout.

**Étape 2.** Remplacez la commande `hostname` par `printenv COULEUR`, et ajoutez à la même tâche :

```yaml
      environment:
        COULEUR: bleu
```

Relancez : la commande affiche `bleu`. `environment:` définit une variable d'environnement pour la tâche. Placé au niveau du play, à côté de `hosts:`, il vaut pour toutes ses tâches. C'est aussi le moyen de donner `ANSIBLE_CONFIG` à une commande lancée par un playbook.

**Étape 3.** Remplacez la commande par `pwd` et relancez. Le dossier affiché est celui **du playbook**, pas celui d'où vous avez lancé la commande. Déplacez `lab.yml` dans `playbooks/`, relancez, puis remettez-le à sa place : le dossier affiché change avec lui.

**Étape 4.** Remettez `hostname`. Remplacez la tâche d'affichage par une tâche `ansible.builtin.copy` qui écrit ce nom dans `/tmp/lab03a-machine.txt` sur db1.lab. Au lieu de `src:`, utilisez `content:`, qui prend directement un texte :

```yaml
        content: "{{ machine.stdout }}\n"
```

Ajoutez vous-même `dest:`, `owner:` et `mode:`, puis vérifiez :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lab03a-machine.txt"
```

🔍 **Observation** : la première tâche a tourné sur votre poste, la seconde sur db1.lab, et `register:` a transporté le résultat. Lancez le playbook une seconde fois : rien ne change. Sans `changed_when: false`, la commande de lecture serait comptée comme un changement à chaque passage.

## 🧹 Nettoyer les exercices

```bash
cd $ANSIBLE_TRAINING/labs/decouvrir/configuration-ansible
rm lab.yml roles/check_disk/tasks/main.yml playbooks/disque.yml
rmdir roles/check_disk/tasks roles/check_disk roles playbooks
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/lab03a-machine.txt state=absent"
```

Gardez `ansible.cfg` : le challenge s'en sert.

## 🔍 Observations à noter

- **Un seul fichier est lu**, le premier trouvé : `ANSIBLE_CONFIG` > `./ansible.cfg` > `~/.ansible.cfg` > `/etc/ansible/ansible.cfg`.
- **3 sections principales** : `[defaults]`, `[privilege_escalation]`, `[ssh_connection]`.
- **`ansible-config dump --only-changed --type all`** montre ce qui est défini, et par quel fichier ou quelle variable.
- **`ansible-config validate --type all`** signale les noms d'options inconnus.
- **Variables d'env** : `ANSIBLE_FORKS`, `ANSIBLE_HOST_KEY_CHECKING`, etc. surchargent le fichier.
- **Callbacks** activés via `callbacks_enabled = ansible.posix.profile_tasks, ...`.
- **`roles_path`** sert quand les rôles ne sont pas à côté du playbook.
- **`delegate_to: localhost`** exécute une tâche sur votre poste, depuis le dossier du playbook.

## 🤔 Questions de réflexion

1. Que se passe-t-il si **deux** `ansible.cfg` existent : un dans `./` et un dans `~/.ansible.cfg` ?
2. Pourquoi `host_key_checking = False` est-il **acceptable en lab** mais **dangereux en prod** ?
3. Quelle option `[ssh_connection]` est **incompatible** avec `Defaults requiretty` dans `/etc/sudoers` ?
4. Comment **désactiver** un callback temporairement sans modifier `ansible.cfg` ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md) — créer un `ansible.cfg` qui active `profile_tasks`, force `forks=20`, et déposer un fichier preuve qui contient le résultat de `ansible-config dump --only-changed --type all`.

## 💡 Pour aller plus loin

- **Lab 91** : tuning performances avancé (pipelining, ControlPersist).
- **`ansible-config view`** : affiche le contenu de l'`ansible.cfg` lu.
- **`ansible-config init --disabled > ansible.cfg`** : génère un fichier de config vide avec **toutes** les options documentées.
- **Variables d'env exhaustives** : voir `ansible-config list` pour la liste complète.

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint --profile production labs/decouvrir/configuration-ansible/challenge/solution.yml
```

> 💡 **Astuce** : `ansible-lint` ne vérifie pas le contenu d'`ansible.cfg`. Pour le contrôler : `ansible-config validate --type all`.
