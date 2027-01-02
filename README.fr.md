# Formation Ansible : RHCE EX294

**Langue :** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/ansible-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/ansible-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/ansible-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/ansible-training)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/ansible-training.svg)](https://score.getplumber.io/github.com/stephrobert/ansible-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![License: CC BY-SA 4.0](https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey.svg)](./LICENSE)

Formation **Ansible** pratique, pilotée par la CLI
[`dsoxlab`](https://github.com/stephrobert/dsoxlab). Ce dépôt est le **catalogue
de labs** de la formation Ansible de
[www.stephane-robert.info](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/),
orientée certification **RHCE (EX294)**, avec l'idempotence comme fil rouge.

## Ce que c'est

`ansible-training` est un **dépôt de contenu**, pas une application. Il fournit :

- des **labs guidés**, avec des instructions précises,
- des **challenges** sans pas-à-pas, pour vérifier l'autonomie,
- un **examen blanc** EX294 qui synthétise l'ensemble,
- une **validation automatisée** qui prouve l'état des managed nodes (et non
  qu'un playbook a été écrit),
- un **scoring** avec des indices à coût variable.

La CLI `dsoxlab` est le point d'entrée unique : elle prépare un lab, affiche la
mission, valide, note et rend compte. Elle vit dans **son propre dépôt** et
s'installe **séparément** : elle ne fait pas partie de ce dépôt.

## Prérequis

- Python 3.12+ et [`uv`](https://docs.astral.sh/uv/) : ansible-core 2.21 exige 3.12 ou plus
- [`mise`](https://mise.jdx.dev/) pour la chaîne Ansible (voir ci-dessous)
- `git`
- **KVM/libvirt** : les labs ont besoin de 4 VMs AlmaLinux 9 (1 control node,
  3 managed nodes). Comptez ~6 Go de RAM. Les disques des VMs totalisent 60 Go,
  alloués à la demande : environ 1,5 Go sont occupés juste après la création.
- **Terraform** 1.5+ (voir ci-dessous)

## Installation

### 1. Préparer le poste (Debian ou Ubuntu)

```bash
# Paquets de compilation : le module Python de libvirt se compile pendant
# `mise install`, et ansible-core ne s'installe pas sans eux
sudo apt install git pkg-config libvirt-dev gcc python3-dev

# libvirt et QEMU (le firmware EFI OVMF vient avec, en paquet recommandé)
sudo apt install libvirt-daemon-system qemu-system-x86

# Accès à libvirt sans sudo
sudo usermod -aG libvirt $USER

# Pool de stockage `default` : une installation neuve de libvirt n'en a pas
sudo virsh pool-define-as default dir --target /var/lib/libvirt/images
sudo virsh pool-build default
sudo virsh pool-start default
sudo virsh pool-autostart default
```

Installe ensuite **Terraform** (1.5 au minimum) depuis le
[dépôt officiel d'HashiCorp](https://developer.hashicorp.com/terraform/install) :
`dsoxlab provision` s'en sert pour créer les VMs. Ses commandes utilisent
`wget`, `gpg` et `lsb_release`, absents d'une Debian minimale :
`sudo apt install wget gpg lsb-release` d'abord.

`dsoxlab doctor` vérifie tout cela et donne la commande de chaque étape qui
manque.

### 2. Installer le catalogue et monter les VMs

```bash
# La CLI dsoxlab (outil externe, hors de ce dépôt)
uv tool install dsoxlab        # ou : pipx install dsoxlab

# Ce catalogue de labs
git clone https://github.com/stephrobert/ansible-training.git
cd ansible-training

# La chaîne Ansible, aux versions de l'examen
mise install                   # ansible-core 2.21.7, ansible-lint 26.11.1, molecule, yamllint

# Activer mise dans le shell, sinon `ansible` répond « command not found ».
# Puis ouvre un nouveau terminal. Sans activation : `mise exec -- ansible …`
echo 'eval "$(mise activate bash)"' >> ~/.bashrc

# Les collections Ansible du catalogue
# --no-deps : rien n'est cherché sur Galaxy, les dépendances sont dans le fichier
mise exec -- ansible-galaxy collection install -r requirements.yml --no-deps

# La clé SSH que dsoxlab pose sur les VMs
dsoxlab instructor bootstrap

# Les 4 VMs, préparées (~5 min)
mise run provision

# Parcourir et jouer
dsoxlab list-labs
dsoxlab run <id-du-lab>
dsoxlab check <id-du-lab>
```

### Ton premier lab

**Commence par la section `decouvrir`.** `bootstrap` prépare l'infrastructure,
elle n'est pas le point d'entrée pédagogique.

```bash
dsoxlab use decouvrir                 # section de départ
dsoxlab next                          # → decouvrir-declaratif-vs-imperatif
```

Puis, pour ce lab comme pour tous les autres, le même cycle en quatre temps :

```bash
dsoxlab course <id>        # 1. le contexte, puis le cours
dsoxlab challenge <id>     # 2. ce qui t'est demandé
dsoxlab run <id>           # 3. prépare ton espace de travail et t'y place
dsoxlab check <id>         # 4. valide et note
```

`run` est l'étape que l'on oublie : c'est elle qui crée les fichiers sur
lesquels tu travailles, et pour un lab `vm`, qui met les managed nodes dans
l'état décrit par le scénario. Un `check` lancé sans `run` échoue en annonçant
que rien n'est fait, ce qui est vrai mais trompeur.

**Les 25 labs `shell` ne demandent aucune machine virtuelle** : écrire du YAML,
un template Jinja2, un inventaire, jouer Molecule ou `ansible-lint` se fait sur
ton poste. Tu peux donc commencer sans provisionner quoi que ce soit, et ne
monter les 4 VMs qu'au moment d'aborder les labs `vm`.

> ⚠️ **`mise run provision`, et non `dsoxlab provision` seul.** La CLI monte les
> VMs et leur cloud-init en équipe une partie : les comptes, `sshd`, `firewalld`
> et `python3-firewall`, `lvm2`. Les labs supposent en plus `chrony`, les paquets
> Python des modules, les noms du lab dans `/etc/hosts`, SELinux en enforcing et
> le fuseau horaire : c'est le playbook `bootstrap/prepare-managed-nodes.yml`.
> La tâche `mise` enchaîne le provisioning et cette préparation.
>
> Pour rejouer la seule préparation : `mise run bootstrap-nodes`.

`dsoxlab doctor` vérifie l'environnement (Python, pytest, runtimes, labs
détectés). `mise run setup-hosts` et `mise run setup-ssh` rendent les noms du lab
résolvables et configurent SSH pour utiliser la clé du dépôt.

**Pourquoi `mise` en plus de `dsoxlab`** : la version d'`ansible-core` fait
partie de l'exercice : un playbook qui passe sur une version peut échouer sur la
suivante. `mise` la pin, ansible-core 2.21.7, avec la chaîne de lint qui va
avec. `dsoxlab`, lui, ne pilote que les labs.

### Rester à jour

Les labs arrivent dans ce dépôt, la CLI évolue de son côté. Mettez chacun à jour
séparément :

```bash
git pull                       # nouveaux labs
uv tool upgrade dsoxlab        # la CLI (ou : pipx upgrade dsoxlab)
mise install                   # la chaîne Ansible si les versions ont bougé
```

Votre travail en cours vit dans le `challenge/` de chaque lab et n'est pas
versionné : `git pull` apporte les nouveaux labs sans jamais y toucher.

## Comment ça marche

### Le moteur, documenté là où il vit

Ce catalogue se joue avec `dsoxlab`, qui documente lui-même son contrat et ses
commandes. Ce README ne les répète pas, pour ne pas dériver quand le moteur
change (issue dsoxlab #201) :

- le contrat : `meta.yml`, `lab.yaml`, `lab.<langue>.yaml`, les runtimes et
  leurs champs : [contrat](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.fr.md) ;
- les commandes et la vie d'un lab, de `run` à `check` :
  [commandes](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.fr.md) et [jouer un lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.fr.md) ;
- écrire un lab, et ce que contrôle `validate-structure` :
  [guide de l'auteur](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.fr.md).

### Topologie

Réseau libvirt dédié `lab-ansible` (10.10.20.0/24), pour cohabiter avec les
autres labs sans collision.

| Hôte | Rôle | RAM | vCPU |
| --- | --- | --- | --- |
| `control-node.lab` | control node : vous y écrivez vos playbooks | 2048 | 2 |
| `web1.lab` | managed node | 1024 | 1 |
| `web2.lab` | managed node | 1024 | 1 |
| `db1.lab` | managed node | 1536 | 1 |

Les IP ne sont pas déclarées : Terraform les attribue et l'inventaire les lit.
`dsoxlab` injecte à l'exécution les groupes que ciblent les playbooks des labs :
`lab_target` (le control node), `lab_<role>` (un par managed node utilisé) et
`labenv` (tous). Un lab ne code jamais un FQDN en dur.

### Les comptes : `ansible` (service) et `student` (humain)

Le cloud-init pose **deux comptes** sur chaque nœud, tous deux durcis de la même
façon : connexion par **clé SSH uniquement** (`ssh_pwauth: false`), **aucun mot de
passe de login**, et `sudo NOPASSWD:ALL`.

- **`ansible`** : le compte de **service** par lequel toute l'automatisation se
  connecte, dsoxlab comme les playbooks des labs. C'est le `ansible_user` de
  l'inventaire et l'utilisateur du `ssh_config` généré. Se connecter via un compte
  de service dédié, distinct de l'humain, est la **bonne pratique** : les actions
  d'automatisation sont attribuables et le compte se révoque indépendamment. Son
  `NOPASSWD:ALL` est assumé : une automatisation RHCE touche à tout (dnf, systemd,
  LVM, SELinux, firewalld) ; la sécurité tient à la **dédicace** du compte, pas à
  un `sudo` bridé qui casserait l'automatisation.
- **`student`** : le compte **humain**, celui depuis lequel vous lancez `dsoxlab`
  et `ansible` sur le control node. Il existe aussi sur les managed nodes pour le
  debug, mais ce n'est **jamais** lui qui pilote l'automatisation.

Conséquence pratique : quand un lab restreint l'accès SSH (`AllowUsers`) ou fixe un
`remote_user`, c'est **`ansible`** qu'il vise ; restreindre à un autre compte
couperait la connexion de l'automatisation. Pour inspecter un nœud à la main,
`dsoxlab ssh <host>` vous y connecte avec le compte `ansible`.

### Runtimes

| Runtime | Ce qu'il apporte |
| --- | --- |
| `vm` | Terraform + libvirt. Les vrais managed nodes : services, paquets, utilisateurs, stockage, et la **persistance après reboot**. 88 labs. |
| `shell` | Ce qui reste local au poste : écrire du YAML, un template Jinja2, un inventaire, jouer Molecule ou ansible-lint. 25 labs. |

Les VMs se provisionnent une fois avec `dsoxlab provision` et se détruisent avec
`dsoxlab destroy`.

### Le modèle de validation

La validation **prouve l'état du système, elle ne fait pas confiance**. Chaque
lab livre des tests `pytest` / `pytest-testinfra` sous `challenge/tests/` qui
vérifient des faits sur la machine : le service tourne **et** est activé, le
fichier déployé a le bon contenu **et** le bon propriétaire. Un test qui se
contente de vérifier qu'une commande a été tapée est refusé.

Deuxième exigence, propre à Ansible : **l'idempotence**. Un lab dont la solution
rejouée annonce encore des `changed` est un lab faux. C'est le piège qui fait
échouer les candidats RHCE, donc les tests le prouvent quand le sujet le
justifie.

- En mode formateur, une fixture du `conftest.py` racine **rejoue la solution de
  référence** avant les tests, pour prouver que la solution elle-même est juste.
- Dans `dsoxlab check` (le chemin de l'apprenant), ce rejeu est **désactivé**
  (`LAB_NO_REPLAY=1`) : les tests valident son propre travail.

### Scoring, indices, avancement

`check` enregistre un score (tests passés sur total, moins le coût des indices
utilisés). Les indices sont **à coût variable** : en révéler un retire des
points, d'où leur caractère volontaire. L'historique vit dans une base SQLite
locale au dépôt (`.dsoxlab.db`, non versionnée) ; `dsoxlab scores` et
`dsoxlab progress` la lisent.

### Les solutions restent chiffrées

Les solutions de référence vivent dans `solution/`, **chiffrées avec
`ansible-vault`**. Une solution en clair spoile le lab pour tout le monde, et
l'historique git la garde même après suppression. Un hook `pre-commit` vérifie
l'en-tête de chiffrement à chaque commit plutôt que de faire confiance.

```bash
mise run solutions-status      # vérifie que tout est chiffré
mise run solve <section>/<lab> # pose la solution officielle (formateur)
```

## Catalogue

Les labs vivent sous `labs/` et sont ordonnés par `meta.yml`. La liste ci-dessous
est générée : lancez `python3 scripts/render-readme.py` pour la rafraîchir.

<!-- LABS_LIST_START -->

**115 labs** répartis en **24 sections** (source de vérité : [`meta.yml`](./meta.yml)).

### Bootstrap

Préparation système des managed nodes (jouée par `mise run provision`).

- [`bootstrap-prepare-managed-nodes`](./labs/bootstrap/prepare-managed-nodes/) : Préparer les managed nodes Ansible

### Découvrir Ansible

Premiers contacts : déclaratif vs impératif, installation, CLI, configuration.

- [`decouvrir-declaratif-vs-imperatif`](./labs/decouvrir/declaratif-vs-imperatif/) : Déclaratif vs impératif : pourquoi Ansible ne dérive pas
- [`decouvrir-installation-ansible`](./labs/decouvrir/installation-ansible/) : Installation d'Ansible : vérifier son poste de contrôle ([vidéo](https://youtu.be/bHAyjaUCpUY))
- [`decouvrir-configuration-ansible`](./labs/decouvrir/configuration-ansible/) : ansible.cfg : précédence et options critiques
- [`decouvrir-prise-en-main-cli`](./labs/decouvrir/prise-en-main-cli/) : CLI Ansible : les 8 commandes du quotidien ([vidéo](https://youtu.be/vO00DvSft6c))

### Premiers pas

Premier playbook, premier passage d'ansible-lint, premiers secrets vault.

- [`premiers-pas-premier-playbook`](./labs/premiers-pas/premier-playbook/) : Premier playbook : servir une page web
- [`premiers-pas-ansible-lint`](./labs/premiers-pas/ansible-lint/) : ansible-lint : corriger un playbook avant de le lancer ([vidéo](https://youtu.be/rPbz4kZ8hD0))
- [`premiers-pas-ansible-vault`](./labs/premiers-pas/ansible-vault/) : Premiers pas avec ansible-vault

### Écrire du code Ansible

Structure d'un play, contrôle d'exécution, variables, Jinja2, conditions, boucles, gestion d'erreurs.

- [`ecrire-code-plays-et-tasks`](./labs/ecrire-code/plays-et-tasks/) : Plays et tasks : anatomie et ordre d'exécution
- [`ecrire-code-handlers`](./labs/ecrire-code/handlers/) : Handlers : relire un service seulement quand sa configuration change
- [`ecrire-code-tags`](./labs/ecrire-code/tags/) : Tags : cibler ou ignorer un sous-ensemble de tâches
- [`ecrire-code-checkmode-diff`](./labs/ecrire-code/checkmode-diff/) : Check mode et diff : dry-run et visualisation
- [`ecrire-code-variables-base`](./labs/ecrire-code/variables-base/) : Variables : déclaration et portées
- [`ecrire-code-types-collections`](./labs/ecrire-code/types-collections/) : Types collections : listes, dicts, structures imbriquées
- [`ecrire-code-facts-magic-vars`](./labs/ecrire-code/facts-magic-vars/) : Facts et magic vars : ansible_facts, hostvars
- [`ecrire-code-custom-facts`](./labs/ecrire-code/custom-facts/) : Custom facts : facts.d et ansible_local
- [`ecrire-code-precedence-variables`](./labs/ecrire-code/precedence-variables/) : Précédence des variables : les 22 niveaux
- [`ecrire-code-register-set-fact`](./labs/ecrire-code/register-set-fact/) : register et set_fact : capturer et créer des variables
- [`ecrire-code-parallelisme-strategies`](./labs/ecrire-code/parallelisme-strategies/) : Parallélisme : forks, serial, throttle, strategy
- [`ecrire-code-async-poll`](./labs/ecrire-code/async-poll/) : Async et poll : tâches longues sans bloquer SSH
- [`ecrire-code-delegation`](./labs/ecrire-code/delegation/) : Délégation : delegate_to, run_once, local_action
- [`ecrire-code-lookups`](./labs/ecrire-code/lookups/) : Lookups : récupérer des données externes
- [`ecrire-code-jinja2-base`](./labs/ecrire-code/jinja2-base/) : Jinja2 : interpolation, logique et whitespace
- [`ecrire-code-filtres-jinja-essentiels`](./labs/ecrire-code/filtres-jinja-essentiels/) : Filtres Jinja2 essentiels : default, combine, selectattr
- [`ecrire-code-conditions-when`](./labs/ecrire-code/conditions-when/) : Conditions when : opérateurs et tests Jinja
- [`ecrire-code-boucles-loop`](./labs/ecrire-code/boucles-loop/) : Boucles loop : itérer sur listes et dicts
- [`ecrire-code-boucles-with-deprecated`](./labs/ecrire-code/boucles-with-deprecated/) : Boucles legacy with_* : migrer vers loop
- [`ecrire-code-block-rescue-always`](./labs/ecrire-code/block-rescue-always/) : block, rescue, always : try/catch/finally
- [`ecrire-code-failed-when-changed-when`](./labs/ecrire-code/failed-when-changed-when/) : failed_when et changed_when : redéfinir succès et changement
- [`ecrire-code-ignore-errors`](./labs/ecrire-code/ignore-errors/) : ignore_errors : usage légitime vs anti-pattern
- [`ecrire-code-any-errors-fatal`](./labs/ecrire-code/any-errors-fatal/) : any_errors_fatal : arrêter le play à la première erreur
- [`ecrire-code-filtres-jinja-avances`](./labs/ecrire-code/filtres-jinja-avances/) : Filtres Jinja2 avancés : regex, b64, password_hash
- [`ecrire-code-tests-jinja`](./labs/ecrire-code/tests-jinja/) : Tests Jinja2 : is defined, is mapping, is sequence
- [`ecrire-code-module-template`](./labs/ecrire-code/module-template/) : Module template : validate, backup, whitespace
- [`ecrire-code-lineinfile-vs-template`](./labs/ecrire-code/lineinfile-vs-template/) : lineinfile vs template : quand utiliser quoi
- [`ecrire-code-import-include`](./labs/ecrire-code/import-include/) : Import vs include : statique ou dynamique

### Modules fichiers

Manipulation de fichiers : copy, file, blockinfile, lineinfile, replace, fetch, archive.

- [`modules-fichiers-copy`](./labs/modules-fichiers/copy/) : Module copy : transférer fichiers et contenu inline
- [`modules-fichiers-file`](./labs/modules-fichiers/file/) : Module file : états, permissions et liens symboliques
- [`modules-fichiers-blockinfile`](./labs/modules-fichiers/blockinfile/) : Module blockinfile : bloc multi-lignes idempotent
- [`modules-fichiers-lineinfile`](./labs/modules-fichiers/lineinfile/) : Module lineinfile : modifier une ligne dans un fichier
- [`modules-fichiers-replace`](./labs/modules-fichiers/replace/) : Module replace : remplacer un motif dans un fichier
- [`modules-fichiers-fetch`](./labs/modules-fichiers/fetch/) : Module fetch : rapatrier des fichiers des managed nodes
- [`modules-fichiers-archive-unarchive`](./labs/modules-fichiers/archive-unarchive/) : Modules archive et unarchive : compresser et extraire

### Modules paquets

Gestion paquets agnostique (package), options dnf, dépôts RPM.

- [`modules-paquets-package`](./labs/modules-paquets/package/) : Module package : installation agnostique multi-distro
- [`modules-paquets-dnf-options`](./labs/modules-paquets/dnf-options/) : Module dnf : enablerepo, security, exclude, autoremove
- [`modules-paquets-yum-repository`](./labs/modules-paquets/yum-repository/) : Module yum_repository : déclarer un dépôt RPM

### Modules services

Gestion services systemd et tâches planifiées cron.

- [`modules-services-systemd`](./labs/modules-services/systemd/) : Module systemd_service : gérer les services systemd
- [`modules-services-cron`](./labs/modules-services/cron/) : Module cron : planifier des jobs idempotents

### Modules utilisateurs

Gestion users, groups, clés SSH, sudoers.

- [`modules-utilisateurs-user`](./labs/modules-utilisateurs/user/) : Module user : créer, modifier et supprimer des comptes
- [`modules-utilisateurs-group`](./labs/modules-utilisateurs/group/) : Module group : gérer les groupes Linux
- [`modules-utilisateurs-authorized-key`](./labs/modules-utilisateurs/authorized-key/) : Module authorized_key : clés SSH des utilisateurs
- [`modules-utilisateurs-sudoers`](./labs/modules-utilisateurs/sudoers/) : Module sudoers : gérer les droits sudo sans risque

### Modules RHEL

Spécificités RHEL : firewalld, SELinux, sysctl, mount, parted, filesystem, LVM.

- [`modules-rhel-firewalld`](./labs/modules-rhel/firewalld/) : Module firewalld : gérer le pare-feu RHEL
- [`modules-rhel-sysctl`](./labs/modules-rhel/sysctl/) : Module sysctl : paramètres kernel persistés
- [`modules-rhel-selinux`](./labs/modules-rhel/selinux/) : Module selinux : modes, booléens et contextes
- [`modules-rhel-mount`](./labs/modules-rhel/mount/) : Module mount : gérer fstab et les montages
- [`modules-rhel-parted`](./labs/modules-rhel/parted/) : Module parted : créer une partition disque
- [`modules-rhel-filesystem`](./labs/modules-rhel/filesystem/) : Module filesystem : créer un système de fichiers
- [`modules-rhel-lvm-storage`](./labs/modules-rhel/lvm-storage/) : LVM : chaîner lvg, lvol, filesystem et mount

### Modules réseau

Téléchargement et appels HTTP : get_url, uri.

- [`modules-reseau-get-url`](./labs/modules-reseau/get-url/) : Module get_url : télécharger un fichier HTTP/HTTPS
- [`modules-reseau-uri`](./labs/modules-reseau/uri/) : Module uri : appels API REST

### Modules diagnostic

Inspection et synchronisation : stat, find, assert/fail, wait_for/pause.

- [`modules-diagnostic-stat`](./labs/modules-diagnostic/stat/) : Module stat : inspecter fichiers et dossiers
- [`modules-diagnostic-find`](./labs/modules-diagnostic/find/) : Module find : recherche multi-fichiers
- [`modules-diagnostic-assert-fail`](./labs/modules-diagnostic/assert-fail/) : Modules assert et fail : validation défensive
- [`modules-diagnostic-wait-for-pause`](./labs/modules-diagnostic/wait-for-pause/) : Modules wait_for et pause : synchronisation

### Inventaires

group_vars/host_vars, patterns d'hôtes, inventaire dynamique libvirt.

- [`inventaires-statiques`](./labs/inventaires/statiques/) : Écrire un inventaire statique de zéro : groupes, enfants et variables de groupe
- [`inventaires-group-vars-host-vars`](./labs/inventaires/group-vars-host-vars/) : group_vars et host_vars : structurer les variables
- [`inventaires-patterns-hotes`](./labs/inventaires/patterns-hotes/) : Patterns d'hôtes : wildcards et opérateurs :, &, !
- [`inventaires-dynamique-kvm`](./labs/inventaires/dynamique-kvm/) : Inventaire dynamique KVM avec community.libvirt

### Rôles

Anatomie d'un rôle, variables, handlers, argument_specs, consommation, dépendances, rôles système RHEL.

- [`roles-creer-premier-role`](./labs/roles/creer-premier-role/) : Créer son premier rôle avec ansible-galaxy role init
- [`roles-variables-defaults-vars`](./labs/roles/variables-defaults-vars/) : Variables d'un rôle : defaults/ vs vars/ et précédence
- [`roles-handlers-meta`](./labs/roles/handlers-meta/) : Handlers et meta d'un rôle : notify et galaxy_info
- [`roles-argument-specs`](./labs/roles/argument-specs/) : argument_specs : valider les variables d'entrée d'un rôle
- [`roles-consommer-role`](./labs/roles/consommer-role/) : Consommer un rôle : roles:, import_role, include_role
- [`roles-dependencies`](./labs/roles/dependencies/) : Dépendances entre rôles via meta/main.yml
- [`roles-system-roles`](./labs/roles/system-roles/) : Rôles système RHEL : converger la synchronisation horaire avec timesync

### Tests Molecule

Cycle TDD avec Molecule, scénarios multi-distro.

- [`molecule-introduction`](./labs/molecule/introduction/) : Molecule : anatomie d'un scénario de test
- [`molecule-installation-config`](./labs/molecule/installation-config/) : Molecule : enrichir un scénario au-delà du minimum
- [`molecule-tdd-cycle`](./labs/molecule/tdd-cycle/) : Molecule : développer un rôle users par les tests
- [`molecule-scenarios-multi-distro`](./labs/molecule/scenarios-multi-distro/) : Molecule : tester un rôle sur plusieurs distributions

### Tests Python & lint

testinfra, tox multi-version, ansible-lint profil production.

- [`tests-testinfra`](./labs/tests/testinfra/) : Molecule + testinfra : assertions Python sur un rôle
- [`tests-tox-multiversion`](./labs/tests/tox-multiversion/) : tox : tester un rôle sur plusieurs versions d'ansible-core
- [`tests-ansible-lint-production`](./labs/tests/ansible-lint-production/) : ansible-lint profil production avec pre-commit

### CI/CD

Pipelines GitHub Actions et GitLab CI pour rôles et collections.

- [`ci-github-actions`](./labs/ci/github-actions/) : GitHub Actions : workflow CI pour un rôle
- [`ci-gitlab`](./labs/ci/gitlab/) : GitLab CI : pipeline parallel:matrix pour un rôle

### Galaxy & publication

ansible-galaxy CLI, requirements.yml, audit de rôles tiers, versioning et publication.

- [`galaxy-ansible-galaxy-cli`](./labs/galaxy/ansible-galaxy-cli/) : CLI ansible-galaxy : init, build, install, list, sans Galaxy
- [`galaxy-installer-roles`](./labs/galaxy/installer-roles/) : Installer rôles et collections depuis Git, au commit
- [`galaxy-auditer-role-existant`](./labs/galaxy/auditer-role-existant/) : Auditer un rôle tiers avant de l'adopter
- [`galaxy-versionner-publier`](./labs/galaxy/versionner-publier/) : Versionner et publier un rôle : semver, tags Git, Galaxy

### Ansible Vault

Vault complet : encrypt_string, vault-id multiples, mixtes, dans rôles, intégration HashiCorp/Passbolt.

- [`vault-introduction`](./labs/vault/introduction/) : Ansible Vault : chiffrer un premier fichier de secrets
- [`vault-chiffrer-fichier-variable`](./labs/vault/chiffrer-fichier-variable/) : encrypt_string ou chiffrement du fichier entier
- [`vault-id-multiples`](./labs/vault/id-multiples/) : Vault-ids multiples : isoler dev, staging et prod
- [`vault-playbooks-mixtes`](./labs/vault/playbooks-mixtes/) : Playbooks mixtes : main.yml et vault.yml par groupe
- [`vault-dans-roles`](./labs/vault/dans-roles/) : Vault dans un rôle : defaults en clair, vars chiffré
- [`vault-integration-hashicorp`](./labs/vault/integration-hashicorp/) : Récupérer des secrets depuis HashiCorp Vault ou OpenBao
- [`vault-integration-passbolt`](./labs/vault/integration-passbolt/) : Récupérer des secrets depuis Passbolt

### Execution Environments

ansible-navigator, ansible-builder, EE custom, pipeline CI, debug.

- [`ee-hello`](./labs/ee/hello/) : Premier playbook dans un Execution Environment
- [`ee-inspection`](./labs/ee/inspection/) : Inspecter un Execution Environment et choisir le bon
- [`ee-builder-custom`](./labs/ee/builder-custom/) : Construire un EE sur mesure avec ansible-builder v3
- [`ee-ci-pipeline`](./labs/ee/ci-pipeline/) : Pipeline CI/CD pour Execution Environments
- [`ee-debug`](./labs/ee/debug/) : Déboguer un Execution Environment cassé

### Troubleshooting

Verbosité, debugger interactif, idempotence et performance.

- [`troubleshooting-verbosite`](./labs/troubleshooting/verbosite/) : Niveaux de verbosité, callbacks et no_log
- [`troubleshooting-debugger`](./labs/troubleshooting/debugger/) : Débogueur interactif : debugger: on_failed
- [`troubleshooting-idempotence-perfs`](./labs/troubleshooting/idempotence-perfs/) : Réparer l'idempotence cassée et optimiser les performances

### Collections

Découverte, requirements, création, CI tests, migration depuis un rôle.

- [`collections-decouvrir`](./labs/collections/decouvrir/) : Explorer les collections Ansible : FQCN et structure
- [`collections-navigator`](./labs/collections/navigator/) : Automation content navigator : découvrir un module dans une collection et l'utiliser
- [`collections-requirements`](./labs/collections/requirements/) : requirements.yml : des collections depuis Git, épinglées par commit
- [`collections-creer-custom`](./labs/collections/creer-custom/) : Construire sa propre collection avec un module Python custom
- [`collections-ci-tests`](./labs/collections/ci-tests/) : Matrice CI pour une collection : ansible-core x Python
- [`collections-migration-role`](./labs/collections/migration-role/) : Migrer un rôle standalone vers une collection

### Pratiques avancées

Versionner ses playbooks avec Git, ansible-pull mode GitOps.

- [`pratiques-versionner-git`](./labs/pratiques/versionner-git/) : Versionner ses playbooks avec Git
- [`pratiques-ansible-pull-gitops`](./labs/pratiques/ansible-pull-gitops/) : ansible-pull : pattern GitOps et Edge

### Examen RHCE EX294

Mocks examen complets 4h, 19 tâches chacun, validées par pytest.

- [`rhce-mock-ex294`](./labs/rhce/mock-ex294/) : Examen blanc RHCE EX294 : 19 tâches en 4 heures
- [`rhce-mock-ex294-2`](./labs/rhce/mock-ex294-2/) : Examen blanc RHCE EX294 #2

### Épreuves

Épreuves notées, sans indice : vous livrez, les tests vérifient l'état des machines.

- [`epreuve-converger-un-serveur-web`](./labs/epreuve/converger-un-serveur-web/) : Épreuve : converger un serveur web par un playbook idempotent

<!-- LABS_LIST_END -->

## Dépannage

| Symptôme | Piste |
| --- | --- |
| `UNREACHABLE` sur un managed node | `dsoxlab infra status` (il nomme la cause quand un hôte reste muet) ; les VMs tournent-elles (`virsh list --all`) ? |
| `dsoxlab list-labs` ne montre pas votre lab | son `lab.yaml` lève au parsing : il disparaît sans message |
| Un test passe « sans raison » | cache de facts : `rm -rf .ansible_facts/` |
| Un lab échoue après un autre | état hérité : `dsoxlab clean <id-du-lab>` |
| Lab risqué à jouer | `mise run snapshot` avant, `mise run restore` après |

## Contribuer

- Contributions : voir [CONTRIBUTING](./CONTRIBUTING.md).
- Conduite : [Code de conduite](./CODE_OF_CONDUCT.md) · Sécurité : [SECURITY](./SECURITY.md).
- Publication : [RELEASING](./RELEASING.md) (bundles tar.gz, pas de PyPI).

Un lab est prouvé **dans les deux sens** avant d'être fusionné,
`dsoxlab validate-structure` est vert, et l'énoncé existe en anglais et en
français.

## Licence

Copyright (c) 2026 Stéphane Robert, https://www.stephane-robert.info

Ce catalogue est publié sous licence
[Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](./LICENSE).
Vous pouvez le partager et l'adapter, y compris commercialement, à deux
conditions : créditer Stéphane Robert avec un lien vers le blog et indiquer ce
que vous avez modifié, et distribuer vos contributions sous la même licence.

> L'attribution vit ici plutôt qu'en tête du fichier `LICENSE`, et c'est
> délibéré : GitHub ne reconnaît une licence qu'à son **texte officiel nu**. Un
> en-tête personnalisé au-dessus rend tout le fichier indétectable, le dépôt
> passe en `NOASSERTION`, et le contrôle License de Scorecard tombe de 10 à 9.
