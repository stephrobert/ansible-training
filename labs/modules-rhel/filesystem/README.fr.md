# Lab : le module `filesystem` (créer un système de fichiers, puis s'en servir)

> **Lab autonome.** Pré-requis : les VM du lab répondent au ping Ansible, et les
> collections `community.general` et `ansible.posix` sont installées
> (`ansible-galaxy collection install -r requirements.yml --no-deps` depuis la
> racine du dépôt).
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```

## Rappel

[**Module filesystem Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-filesystem/)

`community.general.filesystem` crée un système de fichiers (`ext4`, `xfs`,
`btrfs`, `swap`…) sur une partition, un volume logique ou un simple fichier. Il
vient après le partitionnement et avant le montage. Avant d'écrire, il lit le
type rendu par `blkid` : si le périphérique porte déjà un autre système de
fichiers, il refuse sans `force: true`. Il ne voit rien d'autre. Un disque
entier découpé en partitions n'a pas de type à lui : `filesystem` avec
`dev: /dev/vdb` efface sa table de partitions, et tout ce que contenaient les
partitions, même sans `force`. Visez toujours la partition (`/dev/vdb1`), jamais
le disque.

Un système de fichiers créé ne sert à rien tant qu'il n'est pas monté. Le
montage se fait avec `ansible.posix.mount`, qui écrit aussi la ligne de
`/etc/fstab` relue au démarrage. Un swap, lui, ne se monte pas : il s'active
avec `swapon`, et sa ligne de `/etc/fstab` porte `none` comme point de montage.

## Objectifs

À la fin de ce lab, vous saurez :

1. Créer un système de fichiers et vérifier son type.
2. Prévoir ce que fait `force: true`, et pourquoi on ne le laisse pas dans un
   playbook.
3. Monter un système de fichiers et l'inscrire dans `/etc/fstab` en une tâche.
4. Formater, activer et inscrire un swap, sans casser l'idempotence.
5. Prouver par un redémarrage que le montage et le swap reviennent seuls.

## Préparation

Tout se passe sur **db1.lab**. `dsoxlab run modules-rhel-filesystem` partitionne
son second disque `/dev/vdb` en deux : `/dev/vdb1` (1 Gio) et `/dev/vdb2` (le
reste). Ces deux partitions sont réservées au challenge : le cours n'y touche
pas. Il travaille sur deux fichiers de `/var/tmp`, que le module traite comme
des disques.

Écrivez vos playbooks dans `labs/modules-rhel/filesystem/lab.yml`, et lancez-les
depuis la racine du dépôt :

```bash
ansible-playbook labs/modules-rhel/filesystem/lab.yml
```

## Exercice 1 : lire l'état du disque

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

```text
NAME   FSTYPE FSVER LABEL UUID FSAVAIL FSUSE% MOUNTPOINTS
vdb
├─vdb1
└─vdb2
```

La colonne `FSTYPE` est vide : les partitions existent, mais ne portent aucun
système de fichiers. `swapon --show` ne renvoie rien non plus : db1 n'a aucun
swap actif.

## Exercice 2 : un système de fichiers dans un fichier image

```yaml
---
- name: Un système de fichiers dans un fichier image
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Réserver 400 Mio dans un fichier
      community.general.filesize:
        path: /var/tmp/essai.img
        size: 400MiB

    - name: Créer un ext4 dans ce fichier
      community.general.filesystem:
        dev: /var/tmp/essai.img
        fstype: ext4
```

`community.general.filesize` crée un fichier de la taille demandée.
`filesystem` y écrit un ext4, comme il le ferait sur une partition. Jouez le
playbook deux fois : le premier passage affiche `changed=2`, le second
`changed=0`. Vérifiez le type :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "blkid /var/tmp/essai.img"
```

```text
/var/tmp/essai.img: UUID="8d1bf0b7-669e-45f2-8a47-75087f8c7fed" TYPE="ext4"
```

L'UUID sera différent chez vous : il est tiré au hasard à chaque création.

## Exercice 3 : changer de type, et le piège de `force`

Remplacez `ext4` par `xfs` dans la seconde tâche, puis jouez le playbook.

<details><summary>Réponse</summary>

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "err": "", "msg": "'/var/tmp/essai.img' is already used as ext4, use force=true to overwrite", "rc": 0}
```

Le module refuse : changer de type efface tout ce que le fichier contient. Il
ne le fait que sur demande explicite.

</details>

Ajoutez `force: true` à la tâche, jouez le playbook, puis relancez `blkid` :
`TYPE="xfs"`. Avant de rejouer le même playbook, notez ce qu'il va afficher
pour la seconde tâche, et si l'UUID va changer.

<details><summary>Réponse</summary>

`changed` à chaque passage, et un nouvel UUID à chaque fois. Avec `force: true`,
le module recrée le système de fichiers même quand le type est déjà le bon :
tout ce qu'il contenait est perdu, à chaque lancement.

</details>

Retirez `force: true` et rejouez : `changed=0`. `force` sert une fois, pour une
conversion voulue. Laissé dans un playbook, il efface les données à chaque
passage.

## Exercice 4 : monter, et inscrire dans `/etc/fstab`

```yaml
---
- name: Déclarer le montage de l'image
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Inscrire /mnt/essai dans fstab
      ansible.posix.mount:
        src: /var/tmp/essai.img
        path: /mnt/essai
        fstype: xfs
        state: present
```

Jouez-le, puis lancez ces deux commandes. Notez d'abord ce que vous attendez de
chacune :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep essai /etc/fstab"
ansible db1.lab -b -m ansible.builtin.command -a "findmnt /mnt/essai"
```

<details><summary>Réponse</summary>

```text
/var/tmp/essai.img /mnt/essai xfs defaults 0 0
```

La ligne est dans `/etc/fstab`, mais `findmnt` sort en erreur (`rc=1`) : rien
n'est monté. `state: present` écrit seulement la ligne de `/etc/fstab`. Le
montage n'aurait lieu qu'au prochain démarrage.

</details>

Changez l'état pour que le montage ait lieu tout de suite, sans perdre la ligne
de `/etc/fstab`. Jouez deux fois, puis relancez `findmnt`.

<details><summary>Une solution</summary>

`state: mounted` monte le système de fichiers, crée le point de montage s'il
manque et écrit la ligne de `/etc/fstab`. Le second passage affiche
`changed=0`.

```text
TARGET     SOURCE     FSTYPE OPTIONS
/mnt/essai /dev/loop0 xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

`SOURCE` vaut `/dev/loop0` : pour monter un fichier, `mount` l'attache à un
périphérique loop. Sur une partition, vous verriez la partition elle-même.

</details>

## Exercice 5 : un fichier de swap

Un swap se prépare en trois temps : le formater, l'activer, l'inscrire dans
`/etc/fstab`. Commencez par la partie la plus simple :

```yaml
---
- name: Un fichier de swap
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Réserver 256 Mio pour le swap
      community.general.filesize:
        path: /var/tmp/essai.swap
        size: 256MiB
        mode: "0600"

    - name: Formater le fichier en swap
      community.general.filesystem:
        dev: /var/tmp/essai.swap
        fstype: swap
```

Le mode `0600` compte : la mémoire des processus est recopiée dans ce fichier.
Sur un fichier lisible par tous, `mkswap` et `swapon` affichent
`insecure permissions 0644, 0600 suggested`, puis activent quand même le swap.

Aucun module n'active un swap. Ajoutez une tâche qui lance
`swapon /var/tmp/essai.swap` avec `ansible.builtin.command`, jouez le playbook
deux fois, et regardez le second passage.

<details><summary>Réponse</summary>

```text
fatal: [db1.lab]: FAILED! => {"changed": true, "cmd": ["swapon", "/var/tmp/essai.swap"], ... "stderr": "swapon: /var/tmp/essai.swap: swapon failed: Device or resource busy" ...}
```

Le premier passage active le swap. Le second relance `swapon` sur un swap déjà
actif, qui refuse. Une commande ne sait pas si son travail est déjà fait : c'est
à vous de le lui dire.

</details>

Faites en sorte que `swapon` ne soit lancé que si le swap n'est pas encore
actif. Lisez d'abord la liste des swaps actifs avec
`swapon --show=NAME --noheadings`, gardez le résultat avec `register:`, puis
conditionnez l'activation avec `when:`.

<details><summary>Une solution</summary>

```yaml
    - name: Lire les swaps actifs
      ansible.builtin.command: swapon --show=NAME --noheadings
      register: swaps_actifs
      changed_when: false

    - name: Activer le swap s'il ne l'est pas
      ansible.builtin.command: swapon /var/tmp/essai.swap
      changed_when: true
      when: "'/var/tmp/essai.swap' not in swaps_actifs.stdout_lines"
```

La lecture ne change rien, d'où `changed_when: false`. L'activation, quand elle
a lieu, change bien quelque chose : `changed_when: true` le dit, et contente
ansible-lint. Au second passage, la tâche est `skipping`.

</details>

Il reste à inscrire le swap dans `/etc/fstab`. Ajoutez une tâche
`ansible.posix.mount` avec `src:`, `fstype: swap`, le point de montage `none`
et un état qui écrit la ligne **sans** chercher à monter quoi que ce soit.

<details><summary>Une solution</summary>

```yaml
    - name: Inscrire le swap dans fstab
      ansible.posix.mount:
        src: /var/tmp/essai.swap
        path: none
        fstype: swap
        state: present
```

`state: mounted` n'a pas de sens ici : un swap ne se monte pas sur un
répertoire. `state: present` écrit la ligne, et c'est elle qui active le swap au
démarrage.

</details>

Jouez le playbook complet deux fois. Le second passage affiche `changed=0`.
Vérifiez :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "swapon --show"
ansible db1.lab -b -m ansible.builtin.command -a "grep essai /etc/fstab"
```

```text
NAME                TYPE SIZE USED PRIO
/var/tmp/essai.swap file 256M   0B   -2
```

```text
/var/tmp/essai.img /mnt/essai xfs defaults 0 0
/var/tmp/essai.swap none swap defaults 0 0
```

## Exercice 6 : la preuve par le redémarrage

Une ligne dans `/etc/fstab` ne prouve rien : une faute de frappe, un mauvais
UUID, et la machine redémarre sans le montage. Redémarrez db1 :

```bash
ansible db1.lab -b -m ansible.builtin.reboot
```

Puis relancez `findmnt /mnt/essai` et `swapon --show`. Le montage et le swap
sont revenus seuls, sans qu'Ansible soit repassé. C'est la seule preuve qui
compte. Le challenge la fait aussi : un de ses tests redémarre db1.

## Nettoyage

Retirez les essais du cours avant le challenge. Ce playbook défait les
exercices dans l'ordre inverse :

```yaml
---
- name: Retirer les essais du cours
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Démonter /mnt/essai et retirer sa ligne de fstab
      ansible.posix.mount:
        path: /mnt/essai
        state: absent

    - name: Lire les swaps actifs
      ansible.builtin.command: swapon --show=NAME --noheadings
      register: swaps_actifs
      changed_when: false

    - name: Désactiver le swap d'essai
      ansible.builtin.command: swapoff /var/tmp/essai.swap
      changed_when: true
      when: "'/var/tmp/essai.swap' in swaps_actifs.stdout_lines"

    - name: Retirer la ligne de swap de fstab
      ansible.posix.mount:
        src: /var/tmp/essai.swap
        path: none
        fstype: swap
        state: absent

    - name: Supprimer les deux fichiers
      ansible.builtin.file:
        path: "{{ item }}"
        state: absent
      loop:
        - /var/tmp/essai.img
        - /var/tmp/essai.swap
```

`state: absent` démonte, retire la ligne de `/etc/fstab` et supprime le point de
montage. Un second passage affiche `changed=0`.

## À retenir

- `filesystem` crée un système de fichiers sur une partition, un volume logique
  ou un fichier. Il refuse de changer un type existant sans `force: true`.
- `force: true` recrée le système de fichiers à chaque passage : on ne le laisse
  jamais dans un playbook.
- `ansible.posix.mount` avec `state: mounted` monte et écrit `/etc/fstab` en une
  tâche ; `state: present` écrit seulement la ligne.
- Un swap se formate avec `filesystem` (`fstype: swap`), s'active avec `swapon`
  sous condition, et s'inscrit avec `path: none` et `state: present`.
- Seul un redémarrage prouve la persistance.

## Questions de réflexion

1. Un playbook garde `force: true` sur la partition d'une base de données.
   Que se passe-t-il au prochain lancement, et comment l'auriez-vous vu venir
   dans la sortie du playbook ?
2. Pourquoi l'activation du swap demande-t-elle deux tâches, alors que le
   montage n'en demande qu'une ?
3. Votre swap figure dans `/etc/fstab` mais n'est pas actif. Il le sera au
   prochain démarrage : pourquoi n'est-ce pas suffisant pour un serveur à court
   de mémoire aujourd'hui ?

## Challenge final

L'énoncé est dans [`challenge/README.fr.md`](challenge/README.fr.md).

## Pour aller plus loin

- `resizefs: true` agrandit le système de fichiers après l'agrandissement de la
  partition ou du volume logique qui le porte.
- `opts:` passe des options à `mkfs`, par exemple une étiquette (`-L donnees`),
  qu'une ligne de `/etc/fstab` peut ensuite désigner avec `LABEL=donnees`.
- Le lab `modules-rhel-lvm-storage` empile un volume logique entre la partition et le
  système de fichiers.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/filesystem/lab.yml
ansible-lint labs/modules-rhel/filesystem/challenge/solution.yml
```
