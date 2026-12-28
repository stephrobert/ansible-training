# Molecule : anatomie d'un scénario de test

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Ce lab tourne sur votre poste, sans les VM du dépôt. Il demande Podman,
> Molecule et la collection `containers.podman`. Molecule vient de
> `mise install`, la collection de
> `ansible-galaxy collection install -r requirements.yml --no-deps`, lancés à la racine
> du dépôt comme l'indique le [README racine](../../../README.fr.md#installation).
> Podman s'installe avec le gestionnaire de paquets de votre distribution.

## 🧠 Rappel

🔗 [**Tester un rôle Ansible avec Molecule**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tdd-molecule-introduction/)

**Molecule** teste un rôle Ansible dans une instance jetable, ici un conteneur
Podman. Un **scénario** décrit ce test. Il vit dans `molecule/default/` à côté
du rôle, et chaque étape du cycle y correspond à un playbook :

| Étape | Playbook | Ce qu'elle fait |
| --- | --- | --- |
| `create` | `create.yml` | crée l'instance |
| `prepare` | `prepare.yml` | pose ce qui manque à l'image, avant le rôle |
| `converge` | `converge.yml` | applique le rôle |
| `idempotence` | `converge.yml` | rejoue le rôle et échoue si une tâche change encore |
| `verify` | `verify.yml` | contrôle l'état de l'instance |
| `destroy` | `destroy.yml` | supprime l'instance |

`molecule.yml` relie le tout. Il déclare quatre choses :

- le **driver**, qui fait naître l'instance. Depuis Molecule 6, le seul driver
  livré s'appelle `default` : il ne connaît ni Podman ni Docker, il joue
  `create.yml` et `destroy.yml`. Ce sont eux qui appellent Podman ;
- les **platforms**, la liste des instances à créer, avec leur image ;
- le **provisioner**, toujours `ansible`, qui joue les playbooks ;
- le **verifier**, qui juge le résultat : `ansible` pour `verify.yml`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Monter un banc Molecule pour un rôle, à partir d'un scénario existant.
2. Lancer les étapes une par une et suivre l'état de l'instance.
3. Écrire un `verify.yml` qui prouve l'état d'un paquet et d'un fichier.
4. Lire l'échec d'une vérification et celui de l'idempotence.
5. Jouer le cycle complet avec `molecule test`.

## 🔧 Préparation

Vérifiez les trois outils :

```bash
cd $ANSIBLE_TRAINING
molecule --version
podman --version
ansible-galaxy collection list containers.podman
```

`molecule --version` doit afficher `molecule 26.12.0` et le driver
`default`. La collection doit apparaître dans une version 1.x.

Tous les fichiers des exercices vont dans `labs/molecule/introduction/essai/`.
Ce dossier est ignoré par Git, et la section Nettoyage le retire.

## 📚 Exercice 1 : un banc d'essai pour un rôle

Le scénario livré dans `molecule/default/` sert le rôle `webserver` du
challenge. Vous allez en reprendre le banc pour un autre rôle, `motd`, qui
installe l'outil `tree` et pose un message d'accueil dans `/etc/motd`.

Ouvrez `molecule/default/molecule.yml` et repérez le driver, la plateforme,
le provisioner et le verifier. Notez trois choses :

- l'image est une variante `-init`, qui démarre systemd. Une image de base
  n'a pas de `/sbin/init` ;
- l'image est fixée par son empreinte `sha256` : l'étiquette seule peut
  désigner une autre image demain ;
- `roles_path` pointe sur le dossier `roles/` du projet. C'est là que Molecule
  cherche le rôle nommé dans `converge.yml`.

Ouvrez ensuite `create.yml` : il tire l'image et démarre le conteneur avec le
module `containers.podman.podman_container`.

**À vous.** Créez le banc :

1. Les dossiers `essai/roles/motd/tasks` et `essai/molecule/default`.
2. Copiez dans `essai/molecule/default/` les fichiers `molecule.yml`,
   `create.yml` et `destroy.yml` du scénario livré.
3. Écrivez `essai/roles/motd/tasks/main.yml` avec deux tâches : installer
   `tree` avec `ansible.builtin.dnf`, puis poser `/etc/motd` avec
   `ansible.builtin.copy`, contenu `Bienvenue sur {{ inventory_hostname }}`,
   mode `0644`.
4. Écrivez `essai/molecule/default/converge.yml` : un play sur `hosts: all`,
   avec `become: true`, qui applique le rôle `motd`.

`become: true` passe les tâches en root. Dans ce conteneur, Molecule se
connecte déjà en root, mais un rôle qui installe des paquets doit le
demander : sur une vraie machine, le compte de connexion n'est pas root.

Placez-vous dans `essai/` et regardez l'état du scénario :

```bash
cd essai
molecule list
```

Le tableau a une ligne par instance. Celle d'`instance-alma10` montre le
driver `default`, et `false` dans les colonnes `Created` et `Converged`.

Créez l'instance, puis relancez `molecule list` et `podman ps` :

```bash
molecule create
molecule list
podman ps
```

`Created` passe à `true`, et Podman montre un conteneur `instance-alma10`.
Appliquez le rôle :

```bash
molecule converge
```

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`molecule converge` saute la création, puisque l'instance existe
(`Skipping, instances already created.`). Dans `molecule list`, `Converged`
vaut maintenant `true`.

## 📚 Exercice 2 : prouver l'état avec verify.yml

`converge` réussi veut dire que les tâches n'ont pas échoué. Il ne dit pas
que la machine est dans l'état voulu. C'est le rôle de `verify.yml`.

**À vous.** Écrivez `molecule/default/verify.yml` : un play sur `hosts: all`,
sans `gather_facts`, avec trois preuves.

1. Le paquet : relevez les paquets avec `ansible.builtin.package_facts`, puis
   vérifiez avec `ansible.builtin.assert` que `'tree' in ansible_facts.packages`.
2. Le fichier : relevez `/etc/motd` avec `ansible.builtin.stat` et
   `register: fichier`, puis vérifiez `fichier.stat.exists`.
3. Le contenu : lisez `/etc/motd` avec `ansible.builtin.slurp` et
   `register: motd`. `slurp` rend le contenu encodé en base64 : vérifiez
   `'Bienvenue sur instance-alma10' in (motd.content | b64decode)`.

Donnez à chaque `assert` un `fail_msg` qui dit ce qui manque. Lancez :

```bash
molecule verify
```

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=6    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**Provoquez une panne.** Dans le rôle, remplacez `Bienvenue sur` par
`Bonjour de`, puis rejouez `molecule converge` et `molecule verify` :

```text
fatal: [instance-alma10]: FAILED! => {
    "assertion": "'Bienvenue sur instance-alma10' in (motd.content | b64decode)",
    "changed": false,
    "evaluated_to": false,
    "msg": "/etc/motd ne salue pas instance-alma10"
}
...
ERROR    [default > verify] Executed: Failed
```

Les preuves sur le paquet et sur le fichier passent : seul le contenu est
faux, et votre `fail_msg` le nomme. Remettez `Bienvenue sur`, puis rejouez
`molecule converge`.

## 📚 Exercice 3 : l'idempotence

Un rôle est idempotent quand un deuxième passage ne change plus rien. Molecule
le contrôle : l'étape `idempotence` rejoue `converge.yml` et échoue si une
tâche rend `changed`.

```bash
molecule idempotence
```

Le récapitulatif montre `changed=0`, et l'étape réussit.

**À vous.** Ajoutez à la fin du rôle une tâche
`ansible.builtin.command: date`, nommée `Noter la date du passage`. Jouez
`molecule converge`, puis `molecule idempotence` :

```text
CRITICAL Idempotence test failed because of the following tasks:
*  => motd : Noter la date du passage
ERROR    [default > idempotence] Executed: Failed
```

Le module `command` ne sait pas si sa commande a modifié quelque chose : il
rend `changed` à chaque fois. Ici, `date` ne modifie rien. Ajoutez
`changed_when: false` sous la tâche, et relancez `molecule idempotence` : elle
réussit.

## 📚 Exercice 4 : le cycle complet

Les commandes des exercices gardent l'instance entre deux passages : c'est ce
qu'on veut pendant qu'on écrit un rôle. `molecule test` part d'une instance
neuve et enchaîne toute la séquence :

```bash
molecule test
```

À la fin, Molecule résume chaque étape :

```text
default > destroy: Executed: Successful
default > syntax: Executed: Successful
default > create: Executed: Successful
default > converge: Executed: Successful
default > idempotence: Executed: Successful
default > verify: Executed: Successful
default > destroy: Executed: Successful
```

Le résumé liste aussi des étapes `Missing playbook` (`prepare`,
`side_effect`, `cleanup`) et une étape `dependency` sans fichier de
dépendances. Ce banc ne les a pas, et ce ne sont pas des erreurs.

`molecule test` détruit l'instance à la fin, même en cas de succès.
`molecule list` affiche de nouveau `Created false`, et `podman ps -a` ne
montre plus `instance-alma10`.

## 🧹 Nettoyage

`molecule test` a déjà détruit l'instance. Retirez le dossier d'essai :

```bash
cd $ANSIBLE_TRAINING/labs/molecule/introduction
rm -r essai
```

## 🔍 Observations à noter

- Le driver `default` ne crée rien seul. Sans `create.yml`, Molecule passe
  l'étape avec `Missing playbook`, puis `converge` échoue sur
  `Could not resolve hostname instance-alma10` : l'instance n'existe pas.
- `converge`, `verify` et `idempotence` réutilisent l'instance existante.
  `molecule test` repart de zéro et détruit tout à la fin.
- `converge` réussi ne prouve pas l'état : `verify.yml` le prouve.
- Une tâche `command` ou `shell` qui ne modifie rien se déclare avec
  `changed_when: false`, sinon l'idempotence échoue.

## 🤔 Questions de réflexion

1. Un collègue écrit un `verify.yml` dont la seule tâche est
   `ansible.builtin.assert` avec `that: [true]`. `molecule test` passe. Que
   prouve-t-il ?

   <details><summary>Réponse</summary>

   Rien : la condition est toujours vraie. Une assertion doit porter sur un
   état relevé dans l'instance, comme un paquet, un fichier ou un contenu.

   </details>

2. Vous mettez au point une tâche du rôle et vous la corrigez dix fois de
   suite. Faut-il lancer `molecule test` à chaque fois ?

   <details><summary>Réponse</summary>

   Non : `molecule converge` puis `molecule verify` gardent l'instance, et vont
   bien plus vite. `molecule test` sert à la fin, pour confirmer que tout
   passe sur une instance neuve.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).
