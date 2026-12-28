# Molecule : enrichir un scénario au-delà du minimum

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Ce lab tourne sur votre poste, sans les VM du dépôt. Il demande Podman,
> Molecule et la collection `containers.podman`, installés comme dans le lab
> [molecule/introduction](../introduction/). Vérifiez :
>
> ```bash
> cd $ANSIBLE_TRAINING
> molecule --version
> podman --version
> ```

## 🧠 Rappel

🔗 [**Molecule : configuration avancée**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-installation-config/)

Un scénario minimal tient en trois fichiers : `molecule.yml`, `converge.yml`
et `verify.yml`. Dès que le rôle suppose quelque chose que l'image n'a pas, ou
qu'on veut le tester avec d'autres valeurs que ses défauts, on enrichit le
scénario :

| Élément | Où | À quoi il sert |
| --- | --- | --- |
| `prepare.yml` | `molecule/default/` | poser dans l'instance ce que le rôle suppose déjà présent |
| `requirements.yml` | `molecule/default/` | déclarer les collections et rôles dont le scénario dépend |
| `host_vars` | `molecule.yml`, sous `provisioner.inventory` | donner des variables à une instance, sans toucher au rôle |
| `test_sequence` | `molecule.yml`, sous `scenario` | choisir les étapes de `molecule test` |
| `callbacks_enabled` | `molecule.yml`, sous `provisioner.config_options.defaults` | activer des callbacks Ansible, comme le temps passé par tâche |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Écrire un `prepare.yml` et savoir quand Molecule le rejoue.
2. Déclarer un `requirements.yml` et le relier au scénario.
3. Surcharger une variable du rôle par `host_vars`, sur la bonne instance.
4. Écrire une `test_sequence` adaptée au scénario.
5. Mesurer le temps de chaque tâche avec `profile_tasks`.

## 🔧 Préparation

Tous les fichiers des exercices vont dans
`labs/molecule/installation-config/essai/`. Ce dossier est ignoré par Git, et
la section Nettoyage le retire.

Le rôle d'essai s'appelle `banniere`. Il écrit un texte dans
`/etc/issue.net` et ajoute `Banner /etc/issue.net` dans la configuration de
sshd, pour que ce texte s'affiche avant chaque connexion SSH.

**À vous.** Montez le banc :

1. Les dossiers `essai/roles/banniere/tasks`, `essai/roles/banniere/defaults`
   et `essai/molecule/default`.
2. Copiez dans `essai/molecule/default/` les fichiers `create.yml` et
   `destroy.yml` du scénario du lab. Copiez aussi le `molecule.yml` du lab
   molecule/introduction : celui de ce lab est à compléter, c'est le challenge.
3. `defaults/main.yml` du rôle : `banniere_texte: "Accès réservé"`.
4. `tasks/main.yml` du rôle, deux tâches :
   - `ansible.builtin.copy` écrit `"{{ banniere_texte }}\n"` dans
     `/etc/issue.net`, mode `0644` ;
   - `ansible.builtin.lineinfile` pose la ligne `Banner /etc/issue.net` dans
     `/etc/ssh/sshd_config`, avec `regexp: '^#?Banner '` et
     `validate: /usr/sbin/sshd -t -f %s`. `validate` fait vérifier le fichier
     par sshd avant de le mettre en place.
5. `converge.yml` : un play sur `hosts: all`, avec `become: true`, qui
   applique le rôle `banniere`.
6. `verify.yml` : lisez `/etc/issue.net` avec `ansible.builtin.slurp`, puis
   vérifiez avec `ansible.builtin.assert` que le texte décodé contient
   `Machine de test`. C'est la valeur que l'exercice 3 donnera à la variable.

## 📚 Exercice 1 : prepare.yml

Placez-vous dans `essai/` et appliquez le rôle :

```bash
cd essai
molecule converge
```

```text
fatal: [instance-alma10]: FAILED! => {"changed": false, "msg": "Destination /etc/ssh/sshd_config does not exist !", "rc": 257}
```

L'image n'a pas de serveur SSH. Le rôle a raison de ne pas l'installer : il
configure la bannière, et sur une vraie machine sshd est déjà là. Ce qui
manque à l'image se pose dans `prepare.yml`, qui tourne entre `create` et
`converge`.

**À vous.** Écrivez `molecule/default/prepare.yml` : un play sur
`hosts: all`, avec `become: true` et `gather_facts: false`, qui installe
`openssh-server` avec `ansible.builtin.dnf`, puis démarre le service `sshd`
avec `ansible.builtin.systemd_service`. Au premier démarrage, sshd génère ses
clés d'hôte. Sans elles, `sshd -t` refuse de valider la configuration :

```text
failed to validate: rc:1 error:sshd: no hostkeys available -- exiting.
```

Relancez `molecule converge`. Molecule joue d'abord `prepare.yml`, puis le
rôle passe :

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Molecule note qu'une instance a été préparée. Au `converge` suivant, il
affiche `WARNING  [default > prepare] Skipping, instances already prepared.`

**Modifiez le prepare.** Ajoutez `iproute` à la liste des paquets, puis
lancez `molecule prepare`. Molecule répond encore
`Skipping, instances already prepared.` et n'installe rien. Pour rejouer
`prepare.yml` sur une instance déjà préparée :

```bash
molecule prepare --force
```

`podman exec instance-alma10 rpm -q iproute` montre alors le paquet. Une
instance neuve, après `molecule destroy`, rejoue aussi le prepare.

## 📚 Exercice 2 : requirements.yml

Le banc dépend de la collection `containers.podman` : c'est elle qui crée le
conteneur dans `create.yml`. Un poste neuf qui ne l'a pas ne peut pas lancer
le scénario.

Sans `type`, une entrée de `requirements.yml` est téléchargée sur le serveur
Galaxy public. Ce lab ne l'utilise pas : Galaxy a subi un incident de sécurité
en décembre 2026, et rien ne garantit le contenu qu'il sert. La collection vient
donc de son dépôt Git, épinglée sur un commit : un tag peut être déplacé, un
commit désigne toujours le même contenu.

Le commit d'une version se lit avec `git ls-remote` :

```bash
git ls-remote https://github.com/containers/ansible-podman-collections.git refs/tags/1.19.2
```

```text
044272fc9dac84209c3252faaed4219f6bf51184	refs/tags/1.19.2
```

**À vous.** Écrivez `molecule/default/requirements.yml` avec une clé
`collections`, qui déclare `containers.podman` 1.19.2 : `name:` l'URL du dépôt
(`https://github.com/containers/ansible-podman-collections.git`),
`type: git`, et `version:` le commit ci-dessus. Lancez :

```bash
molecule dependency
```

```text
HEAD is now at 044272f Release 1.19.2 version
Starting galaxy collection install process
Process install dependency map
Starting collection install process
containers.podman:1.19.2 was installed successfully
INFO     [default > dependency] Dependency completed successfully.
WARNING  [default > dependency] Missing collections requirements file: collections.yml
```

Molecule a cloné le dépôt au commit demandé et installé la collection. Mais il
cherche aussi un `collections.yml`. Par défaut, l'étape `dependency` lit deux
fichiers : `requirements.yml` et `collections.yml`. Pour qu'elle lise un seul
fichier, déclarez-le dans `molecule.yml`, avec `no-deps` :

```yaml
dependency:
  name: galaxy
  options:
    requirements-file: ${MOLECULE_SCENARIO_DIRECTORY}/requirements.yml
    no-deps: true
```

`no-deps: true` fait passer `--no-deps` à `ansible-galaxy`. Sans lui, les
dépendances d'une collection Git seraient cherchées sur Galaxy.
`containers.podman` n'en a aucune, mais `ansible.posix`, `ansible.netcommon` et
d'autres en déclarent : avec `--no-deps`, rien n'est installé qui ne soit pas
écrit dans `requirements.yml`.

Relancez `molecule dependency` : l'avertissement disparaît, et l'étape
finit en `Executed: Successful`.

## 📚 Exercice 3 : host_vars

Lancez `molecule verify` :

```text
fatal: [instance-alma10]: FAILED! => {
    "assertion": "'Machine de test' in (banniere.content | b64decode)",
    "changed": false,
    "evaluated_to": false,
    "msg": "/etc/issue.net ne porte pas « Machine de test »"
}
```

Le rôle a écrit sa valeur par défaut, `Accès réservé`. Pour tester une autre
valeur sans modifier le rôle, on la donne à l'instance dans `molecule.yml` :

```yaml
provisioner:
  name: ansible
  inventory:
    host_vars:
      instance:
        banniere_texte: Machine de test
```

**À vous.** Ajoutez ce bloc `inventory` sous `provisioner`, sans toucher au
reste du bloc. Lancez `molecule converge`, puis `molecule verify`. La
vérification échoue toujours, avec le même message, et `converge` n'a rien
changé (`changed=0`).

La clé sous `host_vars` est un nom d'instance. Aucune instance ne s'appelle
`instance` : la plateforme de `molecule.yml` s'appelle `instance-alma10`.
Molecule n'affiche aucune erreur, la variable est simplement donnée à une
machine qui n'existe pas.

Remplacez `instance:` par `instance-alma10:`, puis relancez
`molecule converge` (`changed=1`) et `molecule verify` :

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

## 📚 Exercice 4 : test_sequence

Détruisez l'instance, puis jouez le cycle complet :

```bash
molecule destroy
molecule test
```

La première ligne utile donne la séquence par défaut :

```text
INFO     [default > discovery] scenario test matrix: dependency, cleanup, destroy, syntax, create, prepare, converge, idempotence, side_effect, verify, cleanup, destroy
```

`idempotence` en fait déjà partie. La séquence contient aussi `side_effect`
et deux `cleanup`, pour lesquels ce banc n'a pas de playbook. Chacun finit en
`Executed: Missing playbook (Remove from test_sequence to suppress)`.

**À vous.** Déclarez dans `molecule.yml` une séquence sans les étapes que le
banc ne sert pas, en gardant `prepare`, `converge`, `idempotence` et
`verify` :

```yaml
scenario:
  test_sequence:
    - dependency
    - destroy
    - syntax
    - create
    - prepare
    - converge
    - idempotence
    - verify
    - destroy
```

Relancez `molecule test`. La séquence affichée est la vôtre, et le bilan ne
compte plus aucune étape manquante :

```text
INFO     [default > discovery] scenario test matrix: dependency, destroy, syntax, create, prepare, converge, idempotence, verify, destroy
...
default                   : actions=9  successful=8  disabled=0  skipped=0  missing=0  failed=0
```

Retirer `idempotence` de cette liste suffirait à faire passer un rôle qui
change quelque chose à chaque passage. Gardez-la.

## 📚 Exercice 5 : le temps passé par tâche

**À vous.** Dans `molecule.yml`, sous `provisioner.config_options.defaults`,
ajoutez :

```yaml
      callbacks_enabled: ansible.posix.profile_tasks, ansible.posix.timer
      result_format: yaml
```

`profile_tasks` mesure chaque tâche, `timer` mesure le playbook entier.
`result_format: yaml` affiche le résultat d'une tâche en YAML au lieu d'une
ligne de JSON, ce qui se lit mieux quand une tâche échoue. Les deux callbacks viennent de la collection `ansible.posix`.

Lancez `molecule converge`. Après chaque playbook, les tâches sont classées de
la plus lente à la plus rapide. Pour `prepare.yml` :

```text
===============================================================================
Installer le serveur SSH, que le rôle suppose présent ------------------ 10.70s
Démarrer sshd, ce qui génère ses clés d'hôte ---------------------------- 1.63s
PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 12 seconds
```

Vos durées seront différentes. L'installation d'un paquet domine presque
toujours : c'est elle qu'on cherche à éviter de rejouer.

## 🧹 Nettoyage

Détruisez l'instance, puis retirez le dossier d'essai :

```bash
molecule destroy
cd $ANSIBLE_TRAINING/labs/molecule/installation-config
rm -r essai
```

`podman ps -a` ne doit plus lister `instance-alma10`.

## 🔍 Observations à noter

- `prepare.yml` tourne une fois par instance. Après une modification :
  `molecule prepare --force`, ou une instance neuve.
- Ce que le rôle suppose présent va dans `prepare.yml`. Ce que le rôle doit
  installer reste dans le rôle.
- Sans `requirements-file`, l'étape `dependency` lit `requirements.yml` et
  cherche aussi `collections.yml`.
- `no-deps: true` dans `molecule.yml` devient `--no-deps` pour
  `ansible-galaxy` : les dépendances s'écrivent dans `requirements.yml`.
- Une clé de `host_vars` qui ne correspond à aucune plateforme est ignorée
  sans message.
- La séquence par défaut de `molecule test` contient déjà `idempotence`.

## 🤔 Questions de réflexion

1. Votre rôle installe nginx et ouvre son port dans firewalld. L'image de test
   n'a pas firewalld. Faut-il ajouter son installation au rôle ou à
   `prepare.yml` ?

   <details><summary>Réponse</summary>

   À `prepare.yml`, si firewalld est déjà présent sur les machines visées :
   le rôle ne gère que nginx et son port. Si le rôle doit aussi fonctionner sur
   des machines sans firewalld, son installation devient une tâche du rôle,
   et le test doit le prouver.

   </details>

2. Un collègue retire `idempotence` de la `test_sequence` parce que
   `molecule test` échouait à cette étape. Qu'a-t-il perdu ?

   <details><summary>Réponse</summary>

   Le contrôle qui montrait qu'une tâche change quelque chose à chaque passage.
   Le défaut est toujours dans le rôle. Il faut corriger la tâche, par exemple
   avec un module idempotent ou `changed_when`.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).
