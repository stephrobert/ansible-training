# Lab 99 : rôles système RHEL, régler l'heure avec `timesync`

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
> [README racine](../../../README.fr.md#installation) pour les détails).

## 🧠 Rappel

🔗 [**Les rôles système RHEL**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/rhel-system-roles/)

Un **rôle système** est un rôle maintenu par le projet
[linux-system-roles](https://linux-system-roles.github.io/), que Red Hat livre
avec sa distribution. Il configure un sous-système (l'heure, le pare-feu,
SELinux, le stockage…) à partir de variables. Vous ne décrivez plus le fichier
de configuration, vous décrivez le résultat voulu : le rôle choisit le démon,
installe le paquet, génère le fichier et redémarre le service.

Le cours travaille sur **web2.lab**. Le challenge, lui, porte sur **db1.lab** :
n'y touchez pas pendant le cours.

## 📦 Paquet ou collection

Le même projet est livré de deux façons :

| | Paquet `rhel-system-roles` | Collection `fedora.linux_system_roles` |
| --- | --- | --- |
| Installation | `dnf install rhel-system-roles`, dépôt AppStream | `ansible-galaxy collection install` |
| Emplacement | `/usr/share/ansible/collections/` et `/usr/share/ansible/roles/` | `~/.ansible/collections/` |
| Nom d'appel | `redhat.rhel_system_roles.timesync` | `fedora.linux_system_roles.timesync` |
| Support | Red Hat | communautaire |

Le paquet pose aussi les rôles sous leurs anciens noms,
`rhel-system-roles.timesync` et `linux-system-roles.timesync`. Sur AlmaLinux
9.9, il est en version 2.4.2. Il tire `ansible-core` 2.14 depuis la
distribution : 12 paquets en tout.

Un rôle est cherché **sur la machine qui lance `ansible-playbook`**, jamais sur
la cible. Dans cette formation, c'est votre poste, et le paquet ne s'installe
qu'avec `dnf`, sur un nœud de contrôle de la famille RHEL. Ce lab utilise donc
la collection, installée par le `requirements.yml` du dépôt. Les deux ne sont
pas à la même version : le paquet 2.4.2 embarque `timesync` 1.14.1, la
collection 1.121.0 embarque `timesync` 1.11.4. Les variables de ce cours sont
les mêmes dans les deux ; la version du paquet en ajoute deux,
`timesync_secure_logging` et `timesync_remove_keyfile_if_no_keys`.

Vérifiez la version installée :

```bash
ansible-galaxy collection list fedora.linux_system_roles
```

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Trouver un rôle système et lire son interface : `defaults/main.yml` et
   `README.md` du rôle.
2. Appeler un rôle système par son nom complet depuis un play.
3. Régler `chronyd` par des variables, sans écrire `/etc/chrony.conf`.
4. Vérifier le résultat en interrogeant le démon, pas seulement le fichier.
5. Prévoir ce que le rôle fait quand une variable disparaît ou qu'une clé est
   mal écrite.

## 🔧 Préparation

Lancez le lab. La session s'ouvre sur votre poste, à la racine du dépôt :

```bash
dsoxlab run roles-system-roles
```

Vérifiez que web2 répond :

```bash
ansible web2.lab -m ansible.builtin.ping
```

## 📚 Exercice 1 : trouver le rôle et lire son interface

Listez les rôles de la collection :

```bash
ansible-doc -t role -l fedora.linux_system_roles
```

La liste compte une quarantaine de rôles, dont `firewall`, `selinux`,
`storage`, `sshd` et `timesync`. `ansible-doc -t role
fedora.linux_system_roles.timesync` n'affiche rien : ce rôle ne décrit pas ses
arguments dans `meta/`. Sa documentation est dans son dossier :

```bash
ls ~/.ansible/collections/ansible_collections/fedora/linux_system_roles/roles/timesync/
```

Les variables publiques d'un rôle sont dans `defaults/main.yml` :

```bash
grep -vE '^\s*#|^$' ~/.ansible/collections/ansible_collections/fedora/linux_system_roles/roles/timesync/defaults/main.yml
```

```yaml
timesync_ntp_servers: []
timesync_ptp_domains: []
timesync_dhcp_ntp_servers: false
timesync_step_threshold: -1.0
timesync_min_sources: 1
timesync_ntp_hwts_interfaces: []
timesync_ntp_provider: ""
timesync_max_distance: 0
timesync_transactional_update_reboot_ok:
timesync_ntp_ip_family: ""
```

Toutes commencent par `timesync_`. C'est ce qui permet d'appeler plusieurs rôles
système dans un même play sans que leurs variables se mélangent.

**À vous** : ouvrez le `README.md` du rôle et trouvez :

1. la clé d'une entrée de `timesync_ntp_servers` qui écrit `pool` au lieu de
   `server` dans `chrony.conf` ;
2. la variable qui règle le seuil de la directive `makestep`, c'est-à-dire
   l'écart au-delà duquel chrony corrige l'horloge d'un coup ;
3. la seule clé obligatoire d'une entrée de `timesync_ntp_servers`.

## 📚 Exercice 2 : sauvegarder et lire l'état de départ

Le rôle va réécrire trois fichiers de web2. Sauvegardez-les dans `/root`, pour
les remettre en place à la fin du cours :

```bash
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/chrony.conf dest=/root/chrony.conf.avant-cours remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/sysconfig/chronyd dest=/root/chronyd.avant-cours remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/sysconfig/network dest=/root/network.avant-cours remote_src=true"
```

Lisez les directives actives de `chrony.conf`, sans les commentaires :

```bash
ansible web2.lab -b -m ansible.builtin.command -a "grep -vE '^#|^$' /etc/chrony.conf"
```

```text
pool 2.almalinux.pool.ntp.org iburst
sourcedir /run/chrony-dhcp
driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
keyfile /etc/chrony.keys
ntsdumpdir /var/lib/chrony
leapsectz right/UTC
logdir /var/log/chrony
```

C'est la configuration livrée par AlmaLinux. `sourcedir /run/chrony-dhcp`
laisse le client DHCP ajouter ses propres serveurs NTP.

## 📚 Exercice 3 : appeler le rôle

Créez `labs/roles/system-roles/cours-heure.yml`. Avec ce que vous avez trouvé à
l'exercice 1, complétez les `???` : un seul serveur, `pool.ntp.org`, déclaré
comme un pool, avec `iburst`, et un seuil de correction de 0,5 seconde.

```yaml
---
- name: Régler l'heure de web2
  hosts: web2.lab
  become: true
  vars:
    timesync_ntp_servers:
      - ???: pool.ntp.org
        ???: true
        iburst: true
    ???: 0.5
  roles:
    - role: ???
```

Pour le rôle, essayez d'abord le nom court, `timesync`, et lancez :

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

```text
[ERROR]: The role 'timesync' was not found in: …/labs/roles/system-roles/roles:~/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:…
```

**À vous** : expliquez pourquoi Ansible ne le trouve pas, puis remplacez-le par
le nom complet du rôle dans la collection.

## 📚 Exercice 4 : prédire le fichier, puis lancer

**À vous** : avant de lancer, écrivez les deux lignes que le rôle va produire
pour votre serveur et pour votre seuil. Dites aussi si `sourcedir` sera encore
là. Puis lancez :

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

La fin de la sortie :

```text
RUNNING HANDLER [fedora.linux_system_roles.timesync : Restart chronyd] *********
changed: [web2.lab]

PLAY RECAP *********************************************************************
web2.lab                   : ok=21   changed=4    unreachable=0    failed=0    skipped=30   rescued=0    ignored=0
```

Comparez avec votre prédiction :

```bash
ansible web2.lab -b -m ansible.builtin.command -a "grep -vE '^#|^$' /etc/chrony.conf"
```

```text
pool pool.ntp.org iburst
makestep 0.5 3
rtcsync
driftfile /var/lib/chrony/drift
ntsdumpdir /var/lib/chrony
```

Le rôle ne modifie pas le fichier d'origine : il le génère en entier. Tout ce
que vous ne lui avez pas demandé disparaît, `sourcedir` compris. Il fait aussi
deux choses que vous n'avez pas demandées :

```bash
ansible web2.lab -b -m ansible.builtin.command -a "head -4 /etc/chrony.conf"
ansible web2.lab -b -m ansible.builtin.command -a "grep PEERNTP /etc/sysconfig/network"
```

```text
#
# Ansible managed
#
# system_role:timesync
```

```text
PEERNTP=no
```

L'en-tête prévient le prochain administrateur que le fichier est généré.
`PEERNTP=no` empêche le client réseau de réinjecter les serveurs NTP du DHCP.
C'est la conséquence de `timesync_dhcp_ntp_servers: false`, la valeur par
défaut.

## 📚 Exercice 5 : interroger le démon

Le fichier dit ce qui est écrit. `chronyc` dit ce que le démon utilise.
Lancez-le juste après le playbook :

```bash
ansible web2.lab -m ansible.builtin.command -a "chronyc tracking"
```

```text
Reference ID    : 00000000 ()
Stratum         : 0
…
Leap status     : Not synchronised
```

Le handler vient de redémarrer `chronyd`, qui n'a encore choisi aucune source.
**À vous** : attendez une minute, relancez la même commande et notez ce qui a
changé dans `Reference ID`, `Stratum` et `Leap status`.

```text
Reference ID    : 2D0D692C (45-13-105-44.cust.milkywan.net)
Stratum         : 3
…
Leap status     : Normal
```

Les serveurs choisis changent d'un essai à l'autre : le pool en distribue
plusieurs. Regardez-les :

```bash
ansible web2.lab -m ansible.builtin.command -a "chronyc -N sources"
```

```text
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^- pool.ntp.org                  1   6    17    58   +871us[ +871us] +/-   11ms
^+ pool.ntp.org                  2   6    17    58  +1600us[+1589us] +/-   22ms
^* pool.ntp.org                  2   6    17    58   -956us[ -966us] +/-   11ms
^- pool.ntp.org                  1   6    17    58  -2422us[-2422us] +/-   15ms
```

`-N` affiche le nom déclaré dans la configuration au lieu de l'adresse. La
ligne marquée `^*` est la source sur laquelle l'horloge est calée. Une
vérification faite trop tôt après le rôle tombe sur `Not synchronised` : il
faut laisser au démon le temps de choisir.

## 📚 Exercice 6 : rejouer, puis retirer une variable

**À vous** : relancez le playbook sans rien changer, et prédisez la valeur de
`changed` dans le récapitulatif.

```text
web2.lab                   : ok=20   changed=0    unreachable=0    failed=0    skipped=30   rescued=0    ignored=0
```

Supprimez maintenant la ligne du seuil de correction de `cours-heure.yml`.
**À vous** : quelle ligne `makestep` le rôle va-t-il écrire ? Vérifiez sans rien
modifier, avec `--check --diff` :

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml --check --diff
```

```text
--- before: /etc/chrony.conf
+++ after: …/chrony.conf.j2
@@ -7,7 +7,7 @@
 pool pool.ntp.org iburst
 # Allow the system clock to be stepped in the first three updates.
-makestep 0.5 3
+makestep 1.0 3
 # Enable kernel synchronization of the real-time clock (RTC).
 rtcsync
```

Sans la variable, le rôle revient à sa valeur par défaut. Il ne garde rien du
passage précédent, ce que ferait un `lineinfile`. En mode `--check`, le
récapitulatif annonce des changements, mais le fichier n'est pas modifié.
Lancez ensuite le playbook pour de bon, puis vérifiez :

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
ansible web2.lab -b -m ansible.builtin.command -a "grep makestep /etc/chrony.conf"
```

```text
makestep 1.0 3
```

## 📚 Exercice 7 : une clé mal écrite

Dans `cours-heure.yml`, remplacez la clé `hostname` de votre serveur par
`name`. **À vous** : le rôle va-t-il refuser la variable dès le début, ou
avancer jusqu'à une tâche précise ? Lancez :

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

```text
TASK [fedora.linux_system_roles.timesync : Generate chrony.conf file] **********
[ERROR]: Task failed: object of type 'dict' has no attribute 'hostname'
…
web2.lab                   : ok=16   changed=0    unreachable=0    failed=1    skipped=13   rescued=0    ignored=0
```

Le rôle ne vérifie pas ses variables au départ. Il installe ce qu'il faut,
puis échoue en générant le fichier, sans l'avoir modifié. Le message nomme la
clé qui manque. Remettez `hostname`.

## 🧹 Nettoyage

Remettez les trois fichiers d'origine de web2, retirez les sauvegardes, et
redémarrez `chronyd` sur l'ancienne configuration. Le rôle laisse lui aussi des
copies horodatées, terminées par `~`, à côté de chaque fichier qu'il remplace :
retirez-les.

```bash
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/chrony.conf.avant-cours dest=/etc/chrony.conf remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/chronyd.avant-cours dest=/etc/sysconfig/chronyd remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/network.avant-cours dest=/etc/sysconfig/network remote_src=true"
ansible web2.lab -b -m ansible.builtin.shell -a "rm -f /root/*.avant-cours /etc/chrony.conf.*~ /etc/sysconfig/*~"
ansible web2.lab -b -m ansible.builtin.systemd_service -a "name=chronyd state=restarted"
rm labs/roles/system-roles/cours-heure.yml
git status --short
```

`git status --short` ne doit rien afficher.

## 🔍 À retenir

- Un rôle système s'appelle par son nom complet : la collection, puis le rôle.
- Son interface est dans `defaults/main.yml` et son `README.md`. Une variable
  qui n'y figure pas n'est pas faite pour vous.
- Le rôle génère le fichier en entier. Une variable retirée revient à sa valeur
  par défaut au passage suivant.
- `chronyc` dit ce que le démon utilise. Juste après un redémarrage, laissez-lui
  le temps de choisir une source avant de conclure.

## 🤔 Questions de réflexion

1. Vous mettez `timesync_ntp_provider: ntp` sur une machine où seul `chrony`
   est installé. Que fait le rôle ? Cherchez la réponse dans
   `tasks/main.yml`, à la tâche `Install ntp`.
2. Quelle variable remettrait `sourcedir` dans `chrony.conf`, et que
   deviendrait `PEERNTP` ?
3. Sur un nœud de contrôle AlmaLinux, après `dnf install rhel-system-roles`,
   quel nom donneriez-vous au rôle dans `roles:` ? Pourquoi Ansible le trouve-t-il
   sans configuration ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Les autres rôles de la collection** : `firewall`, `selinux`, `storage`,
  `sshd`. Ils suivent la même logique : variables préfixées par le nom du rôle,
  `defaults/main.yml` comme interface, fichiers générés en entier.
- **`timesync_dhcp_ntp_servers: true`** : rejouez le play avec cette variable
  et regardez ce que deviennent `sourcedir` et `PEERNTP`.
