# Niveaux de verbosité, callbacks et `no_log`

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

🔗 [**Verbosité Ansible : -v / -vv / -vvv / -vvvv**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/troubleshooting/verbosite-vvv/)

Chaque `v` ajouté à `ansible-playbook` affiche plus d'informations :

| Option | Ce qu'elle ajoute |
| --- | --- |
| aucune | l'état de chaque tâche (`ok`, `changed`, `failed`) ; en cas d'erreur, les lignes `Origin:` |
| `-v` | le résultat complet de chaque tâche, et le fichier de configuration lu |
| `-vv` | la ligne `task path:` (fichier et ligne) de chaque tâche, et la version d'Ansible |
| `-vvv` | la commande SSH exacte, et le retour brut du module |
| `-vvvv` | les plugins chargés et les options de lancement, avant le premier play |

Aucun niveau ne montre les arguments reçus par un module : il faut pour cela
`ANSIBLE_INJECT_INVOCATION=true`, avec `-vvv`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lire une erreur à ses lignes `Origin:`, sans option.
2. Choisir le niveau de verbosité qui répond à votre question.
3. Afficher les arguments reçus par un module.
4. Lire une erreur de connexion en `-vvv`.
5. Retrouver qui active les callbacks `profile_tasks` et `timer`, et lire leurs
   temps.
6. Afficher les résultats au format YAML.
7. Masquer un secret avec `no_log: true`, sur chaque tâche qui le manipule.

## 🔧 Préparation

Les exercices se font dans un dossier `essai/` du lab. Le nettoyage du lab le
supprime.

```bash
cd $ANSIBLE_TRAINING/labs/troubleshooting/verbosite
mkdir essai
cd essai
```

Toutes les commandes du cours se lancent depuis ce dossier. Les chemins
affichés dans les sorties sont raccourcis en `…/essai/`.

## 📚 Exercice 1 : lire une erreur sans option

Créez `erreur.yml` :

```yaml
---
- name: Lire une erreur
  hosts: db1.lab
  gather_facts: false
  vars:
    nom_service: chronyd
  tasks:
    - name: Afficher le service
      ansible.builtin.debug:
        msg: "Service : {{ nom_servise }}"
```

Le nom de la variable est mal écrit à la dernière ligne. **Avant de jouer le
playbook**, prédisez le numéro de ligne que l'erreur va désigner. Puis jouez-le,
sans aucune option :

```bash
ansible-playbook erreur.yml
```

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'nom_servise' is undefined

Task failed.
Origin: …/essai/erreur.yml:8:7
...
<<< caused by >>>

Finalization of task args for 'ansible.builtin.debug' failed.
Origin: …/essai/erreur.yml:9:7
...
<<< caused by >>>

Error while resolving value for 'msg': 'nom_servise' is undefined
Origin: …/essai/erreur.yml:10:14

 8     - name: Afficher le service
 9       ansible.builtin.debug:
10         msg: "Service : {{ nom_servise }}"
                ^ column 14
```

Trois lignes `Origin:`, de la plus large à la plus précise : la tâche (ligne 8),
le module (ligne 9), puis la valeur fautive (ligne 10, colonne 14). La dernière
est celle qui vous dit où corriger. Le message nomme aussi la variable inconnue :
`'nom_servise' is undefined`.

</details>

Corrigez le nom de la variable et rejouez. La tâche affiche
`"msg": "Service : chronyd"`.

## 📚 Exercice 2 : retrouver la ligne de chaque tâche avec `-vv`

Les lignes `Origin:` n'apparaissent qu'en cas d'erreur. Créez `arguments.yml`,
qui sert aussi aux exercices suivants :

```yaml
---
- name: Voir les arguments d'un module
  hosts: db1.lab
  gather_facts: false
  vars:
    nom_conf: chrony
  tasks:
    - name: Lire le fichier de configuration
      ansible.builtin.stat:
        path: "/etc/{{ nom_conf }}.conf"
      register: conf

    - name: Afficher sa taille
      ansible.builtin.debug:
        msg: "Taille : {{ conf.stat.size }}"
```

Jouez-le en `-vv`. Quelle ligne apparaît sous chaque `TASK`, et quels numéros
porte-t-elle ?

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
Using /home/.../ansible-training/ansible.cfg as config file
...
TASK [Lire le fichier de configuration] ****************************************
task path: …/essai/arguments.yml:8
...
TASK [Afficher sa taille] ******************************************************
task path: …/essai/arguments.yml:13
```

`task path:` donne le fichier et la ligne de chaque tâche, même quand tout se
passe bien : lignes 8 et 13. La ligne `Using … as config file`, elle, apparaît
dès `-v` : elle dit quel `ansible.cfg` a été lu.

</details>

## 📚 Exercice 3 : voir les arguments reçus par un module

La tâche `stat` reçoit un chemin construit avec une variable. **Prédisez** la
valeur exacte de `path` que reçoit le module.

Jouez `arguments.yml` en `-vvv`, et cherchez `module_args` dans la sortie :

```bash
ansible-playbook arguments.yml -vvv | grep -c module_args
```

Le compte vaut `0` : même en `-vvv`, Ansible n'affiche pas les arguments du
module. Relancez la même commande en ajoutant devant elle la variable
d'environnement `ANSIBLE_INJECT_INVOCATION=true`, puis lisez le bloc
`module_args` de la première tâche.

<details><summary>Réponse</summary>

```bash
ANSIBLE_INJECT_INVOCATION=true ansible-playbook arguments.yml -vvv
```

Sortie raccourcie :

```text
ok: [db1.lab] => {
    "changed": false,
    "invocation": {
        "module_args": {
            "checksum_algorithm": "sha1",
            "follow": false,
            "get_attributes": true,
            "get_checksum": true,
            "get_mime": true,
            "get_selinux_context": false,
            "path": "/etc/chrony.conf"
        }
    },
```

Le module a reçu `/etc/chrony.conf` : la variable a été remplacée avant
l'envoi. On voit aussi les options que vous n'avez pas écrites, avec leur valeur
par défaut. Avec `-vv` à la place de `-vvv`, le bloc `invocation` n'apparaît pas,
même avec la variable.

</details>

## 📚 Exercice 4 : lire une erreur de connexion en `-vvv`

Lancez un `ping` vers une machine qui n'existe pas. La virgule après le nom
indique à Ansible une liste de machines, pas un fichier d'inventaire :

```bash
ansible all -i absent.lab, -m ansible.builtin.ping -vvv
```

Dans la sortie, trouvez la commande `ssh` lancée par Ansible, puis l'erreur que
`ssh` lui a renvoyée.

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
<absent.lab> ESTABLISH SSH CONNECTION FOR USER: ansible
<absent.lab> SSH: EXEC ssh -o ControlMaster=auto -o ControlPersist=60s ...
<absent.lab> (255, b'', b'ssh: Could not resolve hostname absent.lab: Name or service not known\r\n')
...
absent.lab | UNREACHABLE! => {
    "changed": false,
    "msg": "Task failed: Failed to connect to the host via ssh: ssh: Could not resolve hostname absent.lab: Name or service not known",
    "unreachable": true
}
```

La ligne `SSH: EXEC` donne la commande exacte. La ligne suivante donne le code
retour de `ssh` (255) et son message. Ici, le nom ne se résout pas : le
problème est le DNS, pas la clé ni le compte. La commande `ssh absent.lab`
lancée à la main donne la même erreur, sans passer par Ansible.

</details>

## 📚 Exercice 5 : les callbacks `profile_tasks` et `timer`

Jouez `arguments.yml` sans option, et regardez la fin de la sortie.

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
TASKS RECAP ********************************************************************
...
Lire le fichier de configuration ---------------------------------------- 0.22s
Afficher sa taille ------------------------------------------------------ 0.02s
PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 0 seconds
```

`TASKS RECAP` vient du callback `profile_tasks` : il classe les tâches de la plus
lente à la plus rapide. `PLAYBOOK RECAP` vient du callback `timer`, qui donne la
durée totale.

</details>

Vous ne les avez pas activés. **Trouvez qui l'a fait** avec
`ansible-config dump --only-changed`, qui liste chaque réglage modifié avec sa
provenance. Filtrez sa sortie sur `CALLBACKS`.

<details><summary>Réponse</summary>

```bash
ansible-config dump --only-changed | grep CALLBACKS
```

```text
CALLBACKS_ENABLED(/home/.../ansible-training/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
```

C'est la ligne `callbacks_enabled` de l'`ansible.cfg` du dépôt.

</details>

La variable `ANSIBLE_CALLBACKS_ENABLED` remplace ce réglage le temps d'une
commande. Rejouez `arguments.yml` avec `ANSIBLE_CALLBACKS_ENABLED=ansible.posix.timer`
devant la commande. **Prédisez** lequel des deux récapitulatifs disparaît.

<details><summary>Réponse</summary>

`TASKS RECAP` disparaît, ainsi que l'heure affichée sous chaque `TASK` :
`profile_tasks` n'est plus chargé. `PLAYBOOK RECAP` reste. Ne donnez pas une
valeur vide à cette variable : ansible-core 2.21.7 s'arrête alors sur
`A non-empty plugin name is required.`

</details>

## 📚 Exercice 6 : afficher les résultats en YAML

Créez `lignes.yml` :

```yaml
---
- name: Lire une sortie longue
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lister deux fichiers
      ansible.builtin.command: ls /etc/hostname /etc/chrony.conf
      register: liste
      changed_when: false

    - name: Afficher les lignes
      ansible.builtin.debug:
        var: liste.stdout_lines
```

Jouez-le en `-v` : le résultat de `command` tient sur une seule ligne, au format
JSON. Le format se change avec `callback_result_format = yaml` dans la section
`[defaults]` d'un `ansible.cfg`, ou le temps d'une commande avec la variable
`ANSIBLE_CALLBACK_RESULT_FORMAT=yaml`. Rejouez en `-v` avec cette variable.

Dans le résultat de `command`, que vaut `stdout_lines` ? La variable
`liste.stdout_lines` est-elle vide pour autant ?

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
ok: [db1.lab] =>
    changed: false
    ...
    stdout: |-
        /etc/chrony.conf
        /etc/hostname
    stdout_lines: <omitted>
TASK [Afficher les lignes] *****************************************************
ok: [db1.lab] =>
    liste.stdout_lines:
    - /etc/chrony.conf
    - /etc/hostname
```

Au format YAML, `stdout_lines` s'affiche `<omitted>` pour ne pas répéter
`stdout`. La variable contient bien la liste : la tâche `debug` l'affiche.

</details>

## 📚 Exercice 7 : masquer un secret avec `no_log`

Créez `secret.yml`. La première tâche porte déjà `no_log: true` :

```yaml
---
- name: Manipuler un mot de passe
  hosts: db1.lab
  gather_facts: false
  vars:
    mot_de_passe: mdp-exercice-1234
  tasks:
    - name: Lire le mot de passe
      ansible.builtin.command: echo "{{ mot_de_passe }}"
      register: lu
      changed_when: false
      no_log: true

    - name: Afficher ce qui a été lu
      ansible.builtin.debug:
        var: lu.stdout
```

**Prédisez** : en `-v`, le mot de passe apparaît-il dans la sortie ? Jouez-le
pour vérifier.

<details><summary>Réponse</summary>

```text
TASK [Lire le mot de passe] ****************************************************
ok: [db1.lab] => {"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result", "changed": false}
TASK [Afficher ce qui a été lu] ************************************************
ok: [db1.lab] => {
    "lu.stdout": "mdp-exercice-1234"
}
```

Le mot de passe apparaît, même sans `-v`. `no_log: true` masque le résultat de
sa tâche, pas la variable enregistrée par `register:`. La tâche `debug` qui
l'affiche n'a pas de `no_log`.

</details>

Corrigez le playbook pour que le mot de passe n'apparaisse plus, même en
`-vvv`. Le `no_log:` se pose au niveau de la tâche, à la hauteur de `name:`,
jamais parmi les arguments du module.

<details><summary>Réponse</summary>

Ajoutez `no_log: true` à la tâche `debug`. Elle affiche alors :

```text
ok: [db1.lab] => {"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result"}
```

</details>

Un secret fuit aussi par `--diff`. Une tâche `copy` qui écrit un secret dans un
fichier affiche, en `--diff`, la ligne ajoutée au fichier, même sans `-v`. La
règle est donc la même pour toutes : `no_log: true` sur chaque tâche qui
manipule le secret.

## 🔍 Observations à noter

- Sans option, une erreur donne ses lignes `Origin:` : la dernière désigne la
  valeur fautive, avec sa ligne et sa colonne.
- `-v` dit quel `ansible.cfg` a été lu ; `-vv` donne la ligne de chaque tâche
  (`task path:`).
- `-vvv` donne la commande SSH exacte : le premier niveau à essayer pour un
  problème de connexion.
- Les arguments reçus par un module demandent `ANSIBLE_INJECT_INVOCATION=true`
  avec `-vvv`.
- `ansible-config dump --only-changed` dit d'où vient chaque réglage.
- `no_log: true` masque le résultat de sa tâche seulement : il se pose sur
  chaque tâche qui manipule le secret.

## 🤔 Questions de réflexion

1. Un playbook échoue avec `Permission denied (publickey)`. Quel niveau de
   verbosité essayez-vous en premier, et quelle ligne lisez-vous ?
2. Pourquoi une CI qui publie ses journaux doit-elle se méfier de `--diff` autant
   que de `-v` ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) : réparer un playbook
qui pose un jeton sur db1, sans qu'aucune sortie ne le montre.

## 🔍 Linter avec `ansible-lint`

Avant le contrôle, validez votre `challenge/solution.yml` :

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/troubleshooting/verbosite/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
respecte ses règles.

## 🧹 Nettoyage

Le cours n'a rien modifié sur db1 : toutes ses tâches lisent. Le nettoyage du lab
retire le dossier `essai/` et ce que le challenge a posé :

```bash
dsoxlab clean troubleshooting-verbosite
```

## 💡 Pour aller plus loin

- `ANSIBLE_SSH_VERBOSITY=3`, avec `-vvv`, fait parler `ssh` lui-même : ses
  lignes `debug1:` apparaissent dans la sortie.
- `ANSIBLE_DEBUG=1` active le mode debug d'ansible-core. La sortie est très
  volumineuse : redirigez-la vers un fichier.
- `ANSIBLE_KEEP_REMOTE_FILES=1` laisse les modules sur la cible, pour inspecter
  celui qui échoue.
