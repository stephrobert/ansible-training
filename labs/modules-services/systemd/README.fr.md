# Lab : gérer des services avec `systemd_service`

> **Lab autonome.** Pré-requis : les 4 VM du lab répondent au ping Ansible
> (`ansible all -m ansible.builtin.ping`). Sinon, lancez `dsoxlab provision` à
> la racine du dépôt.

## Rappel

[**Module systemd_service Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-systemd/)

`ansible.builtin.systemd_service` pilote systemd. Chaque option répond à une
question différente :

- `state:` décide de l'état **maintenant** : `started`, `stopped`,
  `restarted`, `reloaded` ;
- `enabled:` décide du **prochain démarrage** de la machine ;
- `daemon_reload: true` fait relire à systemd les fichiers d'unité ;
- `masked: true` interdit tout démarrage du service, même à la main.

`state:` et `enabled:` sont indépendants : l'un ne règle jamais l'autre.

## Objectifs

À la fin de ce lab, vous saurez :

1. Démarrer un service et le faire revenir après un redémarrage.
2. Choisir entre `reloaded` et `restarted`, et savoir quand `reloaded` échoue.
3. Déposer votre propre fichier d'unité.
4. Faire tourner la nouvelle version d'une unité modifiée.
5. Masquer un service, puis le rendre.

## Préparation

`dsoxlab run modules-services-systemd` joue le `setup.yaml` du lab sur
**web1.lab**. Le cours travaille sur Apache (`httpd`) et sur une petite page
d'état servie par Python. Le challenge portera sur d'autres services.

Écrivez vos playbooks dans `labs/modules-services/systemd/lab.yml`. Deux
commandes lisent l'état d'un service :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl is-active httpd"
ansible web1.lab -b -m ansible.builtin.command -a "systemctl is-enabled httpd"
```

## Exercice 1 : démarrer ne suffit pas

```yaml
---
- name: Apache sur web1
  hosts: web1.lab
  become: true
  tasks:
    - name: Paquet httpd
      ansible.builtin.dnf:
        name: httpd
        state: present

    - name: Démarrer httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: started
```

Jouez le playbook, puis lisez `is-active` et `is-enabled`. Redémarrez ensuite
web1 et relisez les deux :

```bash
ansible web1.lab -b -m ansible.builtin.reboot
```

Avant de lancer le redémarrage, prédisez : Apache tournera-t-il après ?

<details><summary>Réponse</summary>

Avant le redémarrage : `active` et `disabled`. Après : `inactive` et
`disabled`. `state: started` a lancé Apache, mais rien ne le relance au
démarrage suivant.

</details>

Ajoutez `enabled: true` sous `state: started`, jouez deux fois, puis relisez.

<details><summary>Réponse</summary>

Le premier passage répond `changed`, le second `ok`. Apache est `active` et
`enabled` : il reviendra au prochain démarrage.

</details>

## Exercice 2 : recharger ou redémarrer

Certains services savent relire leur configuration sans s'arrêter, d'autres
non. systemd le dit dans la propriété `CanReload` :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p CanReload httpd tuned"
```

Remplacez la tâche de démarrage par une tâche qui recharge Apache :

```yaml
    - name: Recharger httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: reloaded
```

Notez le PID d'Apache, jouez deux fois, puis relisez-le :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p MainPID httpd"
```

<details><summary>Réponse</summary>

`CanReload=yes` pour httpd, `CanReload=no` pour tuned. Le PID ne change pas :
Apache a relu sa configuration sans s'arrêter. Les deux passages répondent
`changed` : un rechargement est une action, pas un état, donc il n'est pas
idempotent.

</details>

Mettez maintenant `name: tuned` dans la même tâche et jouez. Puis remettez
`httpd` avec `state: restarted`, et relisez le PID.

<details><summary>Réponse</summary>

Sur tuned, la tâche échoue :
`Unable to reload service tuned: Failed to reload tuned.service: Job type reload is not applicable for unit tuned.service.`
Un service dont `CanReload` vaut `no` ne se recharge pas. Avec `restarted`,
Apache a un nouveau PID : il a été arrêté puis relancé. `restarted` répond lui
aussi `changed` à chaque passage. C'est pourquoi ces deux états vivent dans des
handlers, pas dans des tâches.

</details>

## Exercice 3 : votre propre unité

Une unité se dépose comme n'importe quel fichier. Celle-ci sert un dossier en
HTTP sur le port 8090, pour la machine seule :

```yaml
---
- name: Page d'état
  hosts: web1.lab
  become: true
  tasks:
    - name: Dossier servi
      ansible.builtin.file:
        path: /srv/page-etat
        state: directory
        mode: "0755"

    - name: Unité page-etat
      ansible.builtin.copy:
        dest: /etc/systemd/system/page-etat.service
        mode: "0644"
        content: |
          [Unit]
          Description=Page d'état interne

          [Service]
          ExecStart=/usr/bin/python3 -m http.server 8090 --bind 127.0.0.1 --directory /srv/page-etat
          DynamicUser=yes

          [Install]
          WantedBy=multi-user.target

    - name: Démarrer et activer page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: started
        enabled: true
```

Jouez deux fois, puis lisez les ports ouverts :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "ss -ltn"
```

<details><summary>Réponse</summary>

Le premier passage répond `changed=3`, le second `changed=0`. La page écoute
sur `127.0.0.1:8090`. Une unité toute neuve est trouvée sans `daemon_reload` :
systemd la charge quand on la demande.

</details>

Changez le port en `8091` dans le fichier d'unité, puis jouez. Lisez les
ports, et ce que systemd sait du fichier :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p NeedDaemonReload page-etat"
```

<details><summary>Réponse</summary>

La copie répond `changed`, mais la page écoute toujours sur 8090.
`NeedDaemonReload=yes` : le fichier a changé sur le disque, et systemd garde
l'ancienne version en mémoire.

</details>

Ajoutez `daemon_reload: true` à la tâche de démarrage, puis jouez encore.

<details><summary>Réponse</summary>

Le passage répond `changed=0`, `NeedDaemonReload` passe à `no`, et la page
écoute **toujours** sur 8090. systemd a relu le fichier, mais le processus en
marche garde l'ancienne commande. `state: started` ne fait rien sur un service
déjà démarré. Il faut le redémarrer.

</details>

## Exercice 4 : relancer seulement quand le fichier change

Le redémarrage ne doit avoir lieu que si le fichier d'unité a changé. C'est le
rôle d'un handler. Ajoutez `notify:` à la tâche de copie, retirez
`daemon_reload` de la tâche de démarrage, et ajoutez le handler à la fin du
play :

```yaml
      notify: Relancer page-etat

  handlers:
    - name: Relancer page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: restarted
        daemon_reload: true
```

Passez le port à `8092`, puis jouez deux fois.

<details><summary>Réponse</summary>

Au premier passage, la copie répond `changed` et le handler tourne : la page
écoute sur 8092. Au second passage, rien ne change et le handler ne tourne
pas : `changed=0`. Le handler fait les deux gestes dans l'ordre : relire le
fichier, puis relancer le service.

</details>

## Exercice 5 : interdire un service

`enabled: false` retire le démarrage automatique, mais n'empêche personne de
lancer le service. Masquer va plus loin :

```yaml
---
- name: Interdire Apache
  hosts: web1.lab
  become: true
  tasks:
    - name: Arrêter et masquer httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: stopped
        masked: true
```

Jouez deux fois, lisez `is-enabled`, puis essayez de lancer Apache à la main :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl start httpd"
```

<details><summary>Réponse</summary>

`changed` puis `ok`. `is-enabled` répond `masked`, et le démarrage manuel est
refusé : `Failed to start httpd.service: Unit httpd.service is masked.`

</details>

Rendez Apache avec `masked: false` et `state: started`, puis relisez
`is-enabled`. Prédisez d'abord : sera-t-il `enabled` ou `disabled` ?

<details><summary>Réponse</summary>

`enabled`. Masquer n'a pas retiré l'activation posée à l'exercice 1 : une fois
démasqué, Apache retrouve l'état d'avant.

</details>

## Exercice 6 : retirer une unité

```yaml
---
- name: Nettoyer
  hosts: web1.lab
  become: true
  tasks:
    - name: Arrêter et désactiver page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: stopped
        enabled: false

    - name: Retirer l'unité
      ansible.builtin.file:
        path: /etc/systemd/system/page-etat.service
        state: absent

    - name: Faire relire les unités à systemd
      ansible.builtin.systemd_service:
        daemon_reload: true

    - name: Arrêter et désactiver httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: stopped
        enabled: false
```

Jouez une fois, puis une seconde fois.

<details><summary>Réponse</summary>

Le premier passage réussit. Le second échoue sur la première tâche :
`Could not find the requested service page-etat: host`. On ne peut pas arrêter
une unité qui n'existe plus. Ce playbook se joue une fois ; pour le rendre
rejouable, il faudrait vérifier d'abord que l'unité existe.

</details>

## Nettoyage

```bash
dsoxlab clean modules-services-systemd
```

Le nettoyage retire les unités du cours et du challenge, démasque les services,
désinstalle Apache, puis rend chronyd et rpcbind démarrés et activés.

## À retenir

- `state: started` agit maintenant, `enabled: true` agit au prochain
  démarrage. Il faut souvent les deux.
- `reloaded` exige un service qui sait recharger (`CanReload=yes`). Sinon, la
  tâche échoue.
- `reloaded` et `restarted` répondent `changed` à chaque passage : on les met
  dans des handlers.
- Après la modification d'un fichier d'unité, `daemon_reload: true` fait relire
  le fichier, et seul un redémarrage fait tourner la nouvelle version.
- `masked: true` interdit même le démarrage manuel. Démasquer rend l'état
  d'avant.

## Questions de réflexion

1. Un handler fait `state: restarted` sans `daemon_reload: true`, après la
   modification d'un fichier d'unité. Que tourne-t-il après le redémarrage ?
2. Vous modifiez la configuration d'Apache avec `template:`. Pourquoi le
   handler peut-il utiliser `reloaded` pour Apache, et pas pour tuned ?

<details><summary>Réponses</summary>

1. L'ancienne version. systemd relance le service avec ce qu'il a en mémoire,
   et `NeedDaemonReload` reste à `yes`. Il faut `daemon_reload: true` dans le
   même handler.
2. Apache déclare une commande de rechargement (`CanReload=yes`) : il relit sa
   configuration sans couper les connexions. tuned n'en déclare pas, et la
   tâche échoue. Pour lui, il faut `restarted`.

</details>

## Challenge final

```bash
dsoxlab challenge modules-services-systemd
```

Le challenge demande d'écrire `challenge/solution.yml` à partir d'un fichier
vide, sur d'autres services. Validation :

```bash
pytest -v labs/modules-services/systemd/challenge/tests/
```

## Pour aller plus loin

- Une unité sans section `[Install]` est `static` : `enabled: true` répond `ok`
  sans rien activer, et `systemctl enable` n'affiche qu'un avertissement. Elle
  ne démarre alors qu'à la demande d'une autre unité.
- `scope: user` pilote les services d'un utilisateur (`systemctl --user`).

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-services/systemd/lab.yml
ansible-lint --profile production labs/modules-services/systemd/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
