# Lab : planifier des jobs avec le module `cron`

> **Lab autonome.** Pré-requis : les 4 VM du lab répondent au ping Ansible
> (`ansible all -m ansible.builtin.ping`). Sinon, lancez `dsoxlab provision` à
> la racine du dépôt.

## Rappel

[**Module cron Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-cron/)

`ansible.builtin.cron` écrit une ligne de crontab. La syntaxe des cinq champs
(minute, heure, jour, mois, jour de semaine) est expliquée dans la leçon Linux
[cron](https://www.stephane-robert.info/docs/admin-serveurs/linux/exploiter/planification/cron/).

Le module range la ligne à deux endroits possibles :

- la crontab d'un compte, par défaut, avec `user:` pour choisir le compte ;
- un fichier de `/etc/cron.d/`, avec `cron_file:`. Chaque ligne y porte le
  compte qui lance le job.

Au-dessus de chaque job, le module écrit un marqueur `#Ansible: <name>`. C'est
par ce marqueur qu'il retrouve sa ligne au passage suivant.

## Objectifs

À la fin de ce lab, vous saurez :

1. Planifier un job dans la crontab d'un compte, et lire la ligne écrite.
2. Écrire un horaire complet, sans oublier la minute.
3. Renommer un job sans laisser de doublon.
4. Écrire un fichier dans `/etc/cron.d/`, avec une variable `MAILTO`.
5. Suspendre, réactiver et retirer un job.

## Préparation

`dsoxlab run modules-services-cron` joue le `setup.yaml` du lab sur **db1.lab**.
Le cours travaille dans la crontab du compte `student` et dans le fichier
`/etc/cron.d/cours-releve`. Le challenge portera sur un autre fichier.

Le setup arrête `crond`, pour le challenge. Pour que les jobs du cours partent
vraiment, rendez-le avec la tâche vue dans le lab `systemd` :

```yaml
---
- name: crond sur db1
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: crond démarré et activé
      ansible.builtin.systemd_service:
        name: crond
        state: started
        enabled: true
```

Écrivez vos playbooks dans `labs/modules-services/cron/lab.yml`. Cette commande
lit la crontab de `student` :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "crontab -l -u student"
```

## Exercice 1 : un premier job

Le job écrit une ligne dans le journal système, avec `logger` :

```yaml
---
- name: Sauvegarde
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Sauvegarder les notes
      ansible.builtin.cron:
        name: Sauvegarde des notes
        minute: "0"
        hour: "2"
        job: /usr/bin/logger -t notes sauvegarde
        user: student
```

Jouez d'abord avec `--check --diff`, puis pour de vrai, deux fois. Lisez la
crontab après chaque passage.

<details><summary>Réponse</summary>

`--check --diff` montre les deux lignes qui seraient ajoutées, sans rien
écrire : la crontab reste vide. Le vrai passage écrit :

```text
#Ansible: Sauvegarde des notes
0 2 * * * /usr/bin/logger -t notes sauvegarde
```

Le second passage répond `ok` : le module a retrouvé son marqueur, et la ligne
dessous est déjà la bonne.

</details>

La tâche porte deux `name`. Celui de la tâche s'affiche à l'écran. Celui du
module s'écrit sur la machine : c'est lui, le marqueur.

## Exercice 2 : l'heure sans la minute

On veut passer la sauvegarde à 3 h. Retirez la ligne `minute: "0"` et mettez
`hour: "3"`. Avant de jouer, prédisez la ligne écrite.

<details><summary>Réponse</summary>

```text
#Ansible: Sauvegarde des notes
* 3 * * * /usr/bin/logger -t notes sauvegarde
```

`minute` vaut `*` par défaut : le job part chaque minute entre 3 h et 3 h 59,
soit 60 fois par nuit.

</details>

Remettez `minute: "0"`, gardez `hour: "3"`, jouez, et relisez la ligne.

## Exercice 3 : renommer un job

Changez seulement le `name` du module en `Sauvegarde nocturne`. Prédisez le
nombre de jobs dans la crontab après le passage, puis jouez deux fois.

<details><summary>Réponse</summary>

Deux jobs :

```text
#Ansible: Sauvegarde des notes
0 3 * * * /usr/bin/logger -t notes sauvegarde
#Ansible: Sauvegarde nocturne
0 3 * * * /usr/bin/logger -t notes sauvegarde
```

Le module ne sait pas qu'un job a été renommé. Il cherche
`#Ansible: Sauvegarde nocturne`, ne le trouve pas, et ajoute un job. L'ancien
continue de tourner. Le second passage répond `ok` : le doublon vient du
changement de nom, pas du nombre de passages.

</details>

Ajoutez une tâche qui retire l'ancien nom :

```yaml
    - name: Retirer l'ancien nom
      ansible.builtin.cron:
        name: Sauvegarde des notes
        user: student
        state: absent
```

Jouez, et relisez la crontab.

<details><summary>Réponse</summary>

Il ne reste que `Sauvegarde nocturne`. `state: absent` retire le marqueur et la
ligne dessous. Pour renommer un job, on retire toujours l'ancien nom.

</details>

## Exercice 4 : un fichier dans `/etc/cron.d`

Nouveau playbook, qui relève la charge de la machine toutes les dix minutes :

```yaml
---
- name: Relevé
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Relevé de la charge
      ansible.builtin.cron:
        name: Releve de la charge
        minute: "*/10"
        job: /usr/bin/uptime
        cron_file: cours-releve
```

Jouez. Lisez le message d'erreur, et corrigez la tâche.

<details><summary>Réponse</summary>

`To use cron_file=... parameter you must specify user=... as well`. Dans
`/etc/cron.d`, chaque ligne nomme le compte qui lance le job. Ajoutez
`user: root`.

</details>

La sortie d'un job part par mail à l'adresse de `MAILTO`, à condition qu'un
serveur de messagerie soit installé. Sans lui, cron la range dans le journal,
sur une ligne `CMDOUT` (`journalctl -t CROND`). Ajoutez une seconde tâche, qui
pose cette variable dans le même fichier :

```yaml
    - name: Destinataire des messages
      ansible.builtin.cron:
        name: MAILTO
        env: true
        value: exploitation@example.com
        cron_file: cours-releve
        user: root
```

Jouez deux fois, puis lisez le fichier et ses droits :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "cat /etc/cron.d/cours-releve"
ansible db1.lab -b -m ansible.builtin.command -a "stat -c '%a %U:%G' /etc/cron.d/cours-releve"
```

<details><summary>Réponse</summary>

```text
MAILTO="exploitation@example.com"
#Ansible: Releve de la charge
*/10 * * * * root /usr/bin/uptime
```

Avec `env: true`, `name` devient le nom de la variable. Le module la place en
tête du fichier, sans marqueur au-dessus. La ligne du job porte `root` en
sixième champ. Le fichier est en `644`, propriété de `root` : le module pose
les bons droits.

Sans `env: true`, la même tâche écrirait un job nommé `MAILTO`, qui lancerait
`exploitation@example.com` chaque minute.

</details>

## Exercice 5 : suspendre un job

Ajoutez `disabled: true` à la tâche du relevé, jouez deux fois, puis relisez le
fichier. Retirez ensuite `disabled: true`, et jouez encore.

<details><summary>Réponse</summary>

Avec `disabled: true`, la ligne est commentée, et le marqueur reste :

```text
#Ansible: Releve de la charge
#*/10 * * * * root /usr/bin/uptime
```

Le second passage répond `ok`. Sans l'option, la ligne revient telle quelle.
Gardez l'horaire et la commande dans la tâche qui suspend : le module réécrit
la ligne avec ce que la tâche contient.

</details>

## Exercice 6 : nettoyer

Écrivez un playbook qui retire, dans cet ordre :

1. la variable `MAILTO` du fichier `cours-releve` ;
2. le job `Releve de la charge` du même fichier ;
3. le job `Sauvegarde nocturne` de la crontab de `student`.

Chaque tâche reprend le `name`, l'emplacement (`cron_file` et `user`, ou `user`
seul) et `state: absent`. Pour la variable, gardez aussi `env: true`. Prédisez
ce qui reste dans `/etc/cron.d/` après le passage, puis jouez deux fois.

<details><summary>Réponse</summary>

```yaml
---
- name: Nettoyer
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer MAILTO
      ansible.builtin.cron:
        name: MAILTO
        env: true
        cron_file: cours-releve
        user: root
        state: absent

    - name: Retirer le relevé
      ansible.builtin.cron:
        name: Releve de la charge
        cron_file: cours-releve
        user: root
        state: absent

    - name: Retirer la sauvegarde
      ansible.builtin.cron:
        name: Sauvegarde nocturne
        user: student
        state: absent
```

Le fichier `cours-releve` a disparu : le module supprime un fichier de
`/etc/cron.d` quand il en retire le dernier job. Retirer la variable en
dernier aurait laissé un fichier vide. Le second passage répond `ok` :
retirer un job absent ne fait rien.

</details>

## Nettoyage

```bash
dsoxlab clean modules-services-cron
```

Le nettoyage retire les jobs et les fichiers du cours et du challenge, puis
rend `crond` démarré et activé.

## À retenir

- Le module retrouve un job par son marqueur `#Ansible: <name>`. Même nom,
  autre horaire : la ligne est mise à jour. Autre nom : un second job est
  ajouté.
- Pour renommer un job, retirez l'ancien nom avec `state: absent`.
- `minute` vaut `*` par défaut. Une heure sans minute lance le job 60 fois.
- Dans `/etc/cron.d`, `user:` est obligatoire : chaque ligne nomme son compte.
- `env: true` fait de `name` une variable, placée en tête du fichier.
- `disabled: true` commente la ligne sans la retirer.

## Questions de réflexion

1. Vous avez écrit à la main, dans la crontab de `student`, la ligne
   `0 3 * * * /usr/bin/logger -t notes sauvegarde`, sans marqueur. Que fait le
   playbook de l'exercice 3 au passage suivant ?
2. Pourquoi ne faut-il jamais mettre de mot de passe dans `job:` ni dans une
   variable `env` d'un fichier de `/etc/cron.d` ?

<details><summary>Réponses</summary>

1. Il ajoute son marqueur au-dessus de la ligne existante, et répond
   `changed`. La crontab ne contient qu'un job : le module a repris la ligne
   identique au lieu d'en écrire une seconde.
2. Le fichier est en `644` : tous les comptes de la machine peuvent le lire.

</details>

## Challenge final

```bash
dsoxlab challenge modules-services-cron
```

Le challenge demande d'écrire `challenge/solution.yml` à partir d'un fichier
vide, sur un autre fichier de `/etc/cron.d`. Validation :

```bash
dsoxlab check modules-services-cron
```

## Pour aller plus loin

- `special_time` remplace les cinq champs : `daily` écrit `@daily`, `reboot`
  écrit `@reboot`. Il ne se combine pas avec `minute` ou `hour` : la tâche
  échoue avec
  `You cannot combine special_time with any of the time or day/date parameters.`
- Sans `env: true`, une tâche `name: PATH` avec `value:` écrit un job qui lance
  la valeur de `PATH` chaque minute.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-services/cron/lab.yml
ansible-lint --profile production labs/modules-services/cron/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
