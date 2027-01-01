# Remettre en ordre la maintenance planifiée de db1

## La situation

Les exports nocturnes de **db1.lab** remplissent `/var/tmp/exports`, et personne
n'a été prévenu quand le disque a frôlé la saturation. L'enquête a trouvé deux
causes. `crond` a été arrêté lors d'une intervention, et jamais relancé.
L'ancien job de purge s'appelait « Purge exports » ; l'équipe DBA veut
désormais le nom « Purge des exports », et une purge à 3 h 30.

Votre mission, depuis **control-node.lab** :

1. Rendre `crond`, maintenant et au prochain démarrage.
2. Réécrire le fichier `/etc/cron.d/maintenance-db` avec un destinataire pour
   les messages, la purge sous son nouveau nom, et un relevé d'espace disque.
3. Ne laisser **aucune trace** de l'ancien job : deux purges qui tournent, c'est
   une de trop.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-cron/

## Challenge : un fichier de maintenance propre

### Énoncé

Sur **db1.lab**, au départ : `crond` est arrêté et désactivé, et
`/etc/cron.d/maintenance-db` ne porte que l'ancien job :

```text
#Ansible: Purge exports
0 4 * * * root find /var/tmp/exports -type f -mtime +7 -delete
```

Écrivez `challenge/solution.yml`, qui amène la machine dans cet état :

1. `crond` est démarré, et activé au démarrage.
2. `/etc/cron.d/maintenance-db` porte la variable
   `MAILTO="dba@example.com"`.
3. Un job nommé **`Purge des exports`** lance, en `root`, chaque nuit à
   **3 h 30** :

   ```text
   find /var/tmp/exports -type f -mtime +7 -delete
   ```

4. Un job nommé **`Releve disque`** lance, en `root`, **toutes les 15
   minutes** : `/usr/bin/df -h /var`.
5. Le fichier ne contient plus ni le marqueur `#Ansible: Purge exports`, ni
   une seconde ligne de purge.
6. Un second passage du playbook répond `changed: 0`.

> 🎯 **Pas de squelette ici, volontairement.** Vous partez d'un fichier vide.
> Le cours a fait les mêmes gestes sur la crontab de `student` et sur le
> fichier `cours-releve` : ici, c'est à vous de les écrire.

### Critères de réussite

- `systemctl is-active crond` et `systemctl is-enabled crond` répondent
  `active` et `enabled`.
- `cat /etc/cron.d/maintenance-db` montre la variable, et les deux jobs avec
  leurs marqueurs :

  ```text
  30 3 * * * root find /var/tmp/exports -type f -mtime +7 -delete
  */15 * * * * root /usr/bin/df -h /var
  ```

- Une seule ligne lance la purge.
- Le second passage répond `changed: 0`.

### 🧩 Bloqué ?

```bash
dsoxlab hint modules-services-cron
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation automatisée

```bash
dsoxlab check modules-services-cron
```

### 🧹 Reset

```bash
dsoxlab clean modules-services-cron
```

Le nettoyage retire `/etc/cron.d/maintenance-db` et `/var/tmp/exports`, puis
rend `crond` démarré et activé.

### 💡 Pour aller plus loin

`-type f` limite la purge aux fichiers ordinaires. Sans lui, `find … -delete`
lancé en `root` retire aussi les dossiers vides, les liens et les sockets de
plus de sept jours.
