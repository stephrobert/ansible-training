# Lab : le module `parted` (partitionner un disque)

> **Lab destructif.** Il efface le disque secondaire `/dev/vdb` de db1.lab.
> Ne jouez jamais ces playbooks sur un disque qui porte des données.
>
> **Lab autonome.** Pré-requis : `ansible-galaxy collection install -r requirements.yml --no-deps`
> (depuis la racine du dépôt). Le disque secondaire **`/dev/vdb`** (5 GiB) de
> **db1.lab** est provisionné par l'infra du lab.

## Rappel

[**Module parted Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-parted/)

`community.general.parted` crée, supprime et inspecte les partitions d'un
disque, en table MBR (`msdos`) ou GPT. Une partition se désigne par son numéro
(`number:`), ses bornes (`part_start:`, `part_end:`) et la table du disque
(`label:`). Le module compare ce qui existe à ce que vous demandez : rejoué, il
ne recrée pas une partition déjà en place. C'est l'étape qui précède
`community.general.filesystem` ou `community.general.lvg`.

## Objectifs

À la fin de ce lab, vous saurez :

1. Créer une partition GPT nommée.
2. Expliquer pourquoi `label:` doit figurer sur chaque tâche.
3. Chaîner des partitions sans trou ni chevauchement.
4. Poser des drapeaux (`lvm`, `esp`) et lire ceux qu'affiche `parted`.
5. Inspecter la table sans rien modifier.

## Préparation

`dsoxlab run modules-rhel-parted` joue le `setup.yaml` du lab, qui rend
`/dev/vdb` vierge : ni partition, ni signature, ni volume LVM, ni entrée
`fstab`. Vérifiez :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk /dev/vdb"
```

Écrivez vos playbooks dans `labs/modules-rhel/parted/lab.yml`. Pour lire la
table, une commande suffit :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "parted -s /dev/vdb unit MiB print"
```

## Exercice 1 : une partition GPT nommée

```yaml
---
- name: Partitionner le disque secondaire
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Partition 1, 1 GiB, nommée data
      community.general.parted:
        device: /dev/vdb
        number: 1
        state: present
        label: gpt
        part_end: 1GiB
        name: data
```

Jouez le playbook deux fois, puis lisez la table. Le premier passage répond
`changed`, le second `ok`. `parted` affiche `Partition Table: gpt` et une
partition `1` nommée `data`. Sans `part_start:`, la partition commence au début
du disque : `parted` la cale sur le premier MiB pour l'alignement.

## Exercice 2 : la tâche qui efface la table

Un collègue ajoute cette tâche pour créer la deuxième partition. Avant de la
jouer, notez ce que `parted print` affichera ensuite.

```yaml
    - name: Partition 2, de 1 GiB à 3 GiB
      community.general.parted:
        device: /dev/vdb
        number: 2
        state: present
        part_start: 1GiB
        part_end: 3GiB
```

Jouez le playbook, lisez la table, puis trouvez la cause.

<details><summary>Réponse</summary>

La table est devenue `msdos` et ne contient plus qu'une partition, de 1 GiB à
3 GiB, que `parted` a numérotée 1 : la partition `data` a disparu. La tâche n'a
pas de `label:`, et le module prend alors `msdos` par défaut. Comme le disque
est en GPT, il pose une nouvelle table `msdos`, ce qui efface les partitions
existantes. Sur une table vide, `parted` donne le numéro 1 à la partition qu'il
crée, quel que soit le `number:` demandé. La tâche répond `changed`, sans
erreur. Avec la version de `community.general` du dépôt, elle n'affiche pas non
plus d'avertissement.

Ajoutez `label: gpt` à cette tâche, puis rejouez tout le playbook : le module
recrée une table GPT, la partition 1 puis la partition 2. Sur un vrai serveur,
les données de la partition 1 seraient perdues.

</details>

## Exercice 3 : une partition pour LVM

Complétez la tâche de la partition 2 pour qu'elle porte le drapeau `lvm`.
L'option `flags:` prend une liste.

```yaml
    - name: Partition 2, de 1 GiB à 3 GiB, pour LVM
      community.general.parted:
        device: /dev/vdb
        number: 2
        state: present
        label: gpt
        part_start: 1GiB
        part_end: 3GiB
        ???
```

Jouez le playbook deux fois. Le second passage doit répondre `ok`. La colonne
`Flags` de `parted print` affiche `lvm` sur la partition 2.

<details><summary>Une solution</summary>

```yaml
        flags: [lvm]
```

</details>

## Exercice 4 : une partition EFI de 256 MiB

Ajoutez une partition 3 nommée `efi-test`, avec `flags: [esp]`. Elle commence
là où finit la partition 2 (`part_start: 3GiB`) et mesure 256 MiB, donc
`part_end: 3328MiB`. Écrivez bien `MiB` : pour `parted`, `MB` vaut
1 000 000 octets et `MiB` 1 048 576 octets, et `3328MB` ne tombe pas au même
endroit. Avant de jouer le playbook, notez ce que la colonne `Flags` affichera
pour cette partition. Lisez ensuite la table avec `unit MiB print`.

<details><summary>Réponse</summary>

La colonne affiche `boot, esp`. Sur une table GPT, `boot` et `esp` désignent le
même drapeau : `parted` les affiche toujours ensemble, que vous ayez demandé
l'un, l'autre ou les deux. Écrire `flags: [boot, esp]` sur cette partition ne
change donc rien, et la tâche répond `ok`.

Sur une table `msdos`, c'est différent : `boot` marque la partition active et
`esp` n'existe pas sous ce nom.

La colonne `Size` affiche `256MiB`.

</details>

## Exercice 5 : le reste du disque pour LVM

Ajoutez une partition 4 qui commence là où finit la partition 3, va jusqu'au
bout du disque et porte le drapeau `lvm`. Le même playbook doit fonctionner
sur ce disque de 5 GiB comme sur un disque de 50 GiB : n'écrivez aucune taille
de disque. Jouez le playbook deux fois, puis lisez la table.

<details><summary>Une solution</summary>

```yaml
    - name: Partition 4, le reste du disque, pour LVM
      community.general.parted:
        device: /dev/vdb
        number: 4
        state: present
        label: gpt
        part_start: 3328MiB
        part_end: "100%"
        flags: [lvm]
```

Le second passage répond `ok`. La partition 4 finit à la dernière position
utilisable du disque, un peu avant sa taille totale : GPT garde une copie de
la table à la fin.

</details>

## Exercice 6 : inspecter sans modifier

Sans `state:`, le module se contente de lire la table. Complétez la tâche
`debug` pour n'afficher que le numéro et les drapeaux de chaque partition.

```yaml
    - name: Lire la table de /dev/vdb
      community.general.parted:
        device: /dev/vdb
        unit: MiB
      register: vdb_info

    - name: Numéros et drapeaux
      ansible.builtin.debug:
        msg: "{{ ??? }}"
```

Chaque élément de `vdb_info.partitions` porte notamment `num`, `begin`, `end`,
`size`, `name` et `flags`.

<details><summary>Une solution</summary>

```yaml
    - name: Numéros et drapeaux
      ansible.builtin.debug:
        msg: "Partition {{ item.num }} : {{ item.flags }}"
      loop: "{{ vdb_info.partitions }}"
```

La boucle affiche une ligne par partition, par exemple
`Partition 2 : ['lvm']`.

</details>

## Exercice 7 : retirer un drapeau

Vous voulez retirer le drapeau `lvm` de la partition 2. Vous remplacez
`flags: [lvm]` par `flags: []`. Avant de jouer le playbook, notez le résultat
attendu, puis vérifiez.

<details><summary>Réponse</summary>

La tâche répond `ok` et le drapeau `lvm` reste en place. Retirer l'option
`flags:` ne le retire pas non plus. Le module ne touche pas aux drapeaux
existants quand la liste est vide ou absente. Pour retirer un drapeau, il faut
passer par `parted` lui-même :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "parted -s /dev/vdb set 2 lvm off"
```

</details>

## Nettoyage

```bash
dsoxlab clean modules-rhel-parted
```

Le nettoyage efface la table de partitions de `/dev/vdb`.

## À retenir

- `label:` sur **chaque** tâche du module : sans lui, une table GPT est
  remplacée par une table `msdos` vide.
- Une partition suivante commence là où finit la précédente (`part_start:`
  égal au `part_end:` d'avant), et `100%` prend le reste du disque.
- Les tailles s'écrivent en `MiB` ou `GiB`. Pour `parted`, `MB` et `GB` sont
  des puissances de 10 et ne tombent pas au même endroit.
- `flags:` est une liste. Sur GPT, `boot` et `esp` sont le même drapeau.
- Une liste `flags:` non vide est la liste complète : les drapeaux qu'elle ne
  cite pas sont retirés. Une liste vide ou absente ne change rien.
- Sans `state:`, le module lit la table et la rend dans `partitions`.

## Questions de réflexion

1. Pourquoi `part_end: 100%` est-il plus sûr qu'une taille fixe pour la
   dernière partition, quand le même playbook sert sur des disques de tailles
   différentes ?
2. Une tâche `ansible.builtin.command: parted -s /dev/vdb mkpart ...` fait le
   même travail au premier passage. Que se passe-t-il au second ?

<details><summary>Réponses</summary>

1. `100%` désigne la fin du disque, quelle que soit sa taille. Une taille
   fixe écrite pour un disque de 50 GiB dépasse la fin d'un disque de 5 GiB, et
   laisse de l'espace perdu sur un disque de 500 GiB.
2. La commande ne sait pas que la partition existe déjà. Au second passage,
   `parted` refuse de créer une partition qui chevauche la première : la tâche
   échoue avec `rc=1`, et la table ne change pas. Au premier passage comme au
   second, `command` ne lit pas l'état avant d'agir. Le module, lui, compare la
   table à ce que vous demandez, et répond `ok`.

</details>

## Challenge final

```bash
dsoxlab challenge modules-rhel-parted
```

Le challenge part d'un disque vierge. Remettez d'abord `/dev/vdb` à blanc :

```bash
dsoxlab reset modules-rhel-parted
```

La remise à zéro rejoue la préparation, qui efface les partitions des
exercices. Le challenge demande ensuite d'écrire `challenge/solution.yml` à
partir d'un fichier vide. Validation :

```bash
pytest -v labs/modules-rhel/parted/challenge/tests/
```

## Pour aller plus loin

- `--check -v` montre, dans le champ `script`, les commandes `parted` que le
  module jouerait, sans rien appliquer. Sans `-v`, `--check` n'affiche que
  `changed`.
- `resize: true` agrandit une partition existante quand `part_end:` augmente.
  Pour réduire, `parted` demande une confirmation : la tâche échoue et la
  partition reste intacte.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/parted/lab.yml
ansible-lint --profile production labs/modules-rhel/parted/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
