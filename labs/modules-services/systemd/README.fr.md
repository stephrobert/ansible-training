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
**web1.lab**. Le cours travaille sur Apache (`httpd`) et sur un petit tableau
de bord servi par Python. Le challenge portera sur d'autres services.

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

Écrivez un play qui recharge Apache avec `state: reloaded`. Notez le PID
d'Apache, jouez deux fois, puis relisez-le :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p MainPID httpd"
```

<details><summary>Réponse</summary>

`CanReload=yes` pour httpd, `CanReload=no` pour tuned. Le PID ne change pas :
Apache a relu sa configuration sans s'arrêter. Les deux passages répondent
`changed` : un rechargement est une action, pas un état, donc il n'est pas
idempotent.

</details>

Visez maintenant tuned avec la même tâche, et jouez. Prédisez d'abord le
résultat, d'après `CanReload`. Puis revenez à httpd avec `state: restarted`,
et relisez le PID.

<details><summary>Réponse</summary>

Sur tuned, la tâche échoue :
`Unable to reload service tuned: Failed to reload tuned.service: Job type reload is not applicable for unit tuned.service.`
Un service dont `CanReload` vaut `no` ne se recharge pas. Avec `restarted`,
Apache a un nouveau PID : il a été arrêté puis relancé. `restarted` répond lui
aussi `changed` à chaque passage. C'est pourquoi ces deux états vivent dans des
handlers, pas dans des tâches.

</details>

## Exercice 3 : votre propre unité

Une unité se dépose comme n'importe quel fichier. Voici le contenu d'une
unité `tableau`, qui sert le dossier `/srv/tableau` en HTTP sur le port 8095,
pour la machine seule :

```ini
[Unit]
Description=Tableau de bord interne

[Service]
ExecStart=/usr/bin/python3 -m http.server 8095 --bind 127.0.0.1 --directory /srv/tableau
DynamicUser=yes

[Install]
WantedBy=multi-user.target
```

Écrivez un play en trois tâches : créer le dossier `/srv/tableau`, déposer ce
fichier dans `/etc/systemd/system/tableau.service` avec `copy` et `content:`,
puis démarrer et activer `tableau`. Jouez deux fois, puis lisez les ports
ouverts :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "ss -ltn"
```

<details><summary>Réponse</summary>

Le premier passage répond `changed=3`, le second `changed=0`. Le tableau
écoute sur `127.0.0.1:8095`. Une unité toute neuve est trouvée sans
`daemon_reload` : systemd la charge quand on la demande.

</details>

Changez le port en `8096` dans le fichier d'unité, puis jouez. Avant de lire
les ports, prédisez : sur quel port le tableau écoute-t-il ? Lisez ensuite les
ports, et ce que systemd sait du fichier :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p NeedDaemonReload tableau"
```

<details><summary>Réponse</summary>

Toujours sur 8095. La copie répond `changed`, mais rien n'a relancé le
service. `NeedDaemonReload=yes` : le fichier a changé sur le disque, et
systemd garde l'ancienne version en mémoire.

</details>

Ajoutez `daemon_reload: true` à la tâche de démarrage. Prédisez encore le port,
puis jouez et relisez.

<details><summary>Réponse</summary>

Le passage répond `changed=0`, `NeedDaemonReload` passe à `no`, et le tableau
écoute **toujours** sur 8095. systemd a relu le fichier, mais le processus en
marche garde l'ancienne commande. `state: started` ne fait rien sur un service
déjà démarré. Il faut le redémarrer.

</details>

## Exercice 4 : relancer seulement quand le fichier change

Le redémarrage ne doit avoir lieu que si le fichier d'unité a changé. C'est le
rôle d'un handler. Transformez votre play :

- retirez `daemon_reload` de la tâche de démarrage ;
- la tâche de copie notifie un handler `Relancer tableau` ;
- écrivez ce handler : il doit faire relire le fichier à systemd **et**
  redémarrer `tableau`, dans une seule tâche.

Passez le port à `8097`, puis jouez deux fois. Lisez les ports après le
premier passage.

<details><summary>Réponse</summary>

Le handler :

```yaml
  handlers:
    - name: Relancer tableau
      ansible.builtin.systemd_service:
        name: tableau
        state: restarted
        daemon_reload: true
```

Au premier passage, la copie répond `changed` et le handler tourne
(`changed=2`) : le tableau écoute sur 8097. Au second passage, rien ne change
et le handler ne tourne pas : `changed=0`. Le module relit d'abord les
fichiers, puis relance le service.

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

Écrivez un play de nettoyage en quatre tâches :

1. arrêter et désactiver `tableau` ;
2. supprimer `/etc/systemd/system/tableau.service` avec `file` et
   `state: absent` ;
3. faire relire les unités à systemd (`daemon_reload: true`, sans `name:`) ;
4. arrêter et désactiver `httpd`.

Jouez-le une fois. Avant le second passage, prédisez : que fera la première
tâche sur une unité qui n'existe plus ? Jouez une seconde fois.

<details><summary>Réponse</summary>

Le premier passage réussit. Le second échoue sur la première tâche :
`Could not find the requested service tableau: host`. On ne peut pas arrêter
une unité que systemd ne connaît plus.

</details>

Rendez le nettoyage rejouable. Remettez d'abord le tableau en place avec votre
play de l'exercice 4. Puis ajoutez en tête du nettoyage une tâche
`ansible.builtin.service_facts`, et ne lancez la première tâche que si
`'tableau.service'` figure dans `ansible_facts['services']`. Jouez deux fois.

<details><summary>Réponse</summary>

```yaml
    - name: Relever les services
      ansible.builtin.service_facts:

    - name: Arrêter et désactiver tableau
      ansible.builtin.systemd_service:
        name: tableau
        state: stopped
        enabled: false
      when: "'tableau.service' in ansible_facts['services']"
```

Le premier passage réussit. Au second, la tâche est `skipping` et le play
répond `changed=0` : le nettoyage se rejoue sans erreur.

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
vide, sur d'autres services. Une fois la solution jouée, validez :

```bash
dsoxlab check modules-services-systemd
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
