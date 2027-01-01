# Lab : LVM avec `lvg`, `lvol`, `filesystem` et `mount`

> **Lab autonome.** Pré-requis : `ansible-galaxy collection install -r requirements.yml --no-deps`
> (depuis la racine du dépôt). Le disque secondaire **`/dev/vdb`** (5 GiB) de
> **db1.lab** est provisionné par l'infra du lab.

## Rappel

[**LVM avec Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/lvm-storage/)

LVM empile trois niveaux. Le volume physique (PV) est un disque ou une
partition préparé pour LVM. Le groupe de volumes (VG) réunit un ou plusieurs
PV en une réserve d'espace. Le volume logique (LV) est taillé dans cette
réserve : c'est lui qu'on formate et qu'on monte, et il peut grandir tant que
le groupe a de la place.

Quatre modules couvrent la chaîne :

- `community.general.lvg` crée le groupe, et prépare au passage les disques
  cités dans `pvs:` en volumes physiques ;
- `community.general.lvol` crée, agrandit ou retire un volume logique ;
- `community.general.filesystem` formate le volume, et peut agrandir le système
  de fichiers ;
- `ansible.posix.mount` le monte et écrit sa ligne dans `/etc/fstab`.

## Objectifs

À la fin de ce lab, vous saurez :

1. Construire un groupe et un volume logique sur un disque vierge.
2. Formater et monter ce volume.
3. Agrandir le volume et son système de fichiers sans démonter.
4. Écrire une taille qui reste idempotente.
5. Comprendre pourquoi une réduction ou une suppression est refusée, et
   défaire la chaîne dans le bon ordre.

## Préparation

`dsoxlab run modules-rhel-lvm-storage` joue le `setup.yaml` du lab, qui rend
`/dev/vdb` vierge. Vérifiez :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

Écrivez vos playbooks dans `labs/modules-rhel/lvm-storage/lab.yml`. Trois
commandes lisent l'état, à chaque niveau de la chaîne :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "vgs vg_cours"
ansible db1.lab -b -m ansible.builtin.command -a "lvs vg_cours"
ansible db1.lab -b -m ansible.builtin.command -a "df -h /srv/notes"
```

## Exercice 1 : le groupe de volumes

```yaml
---
- name: Volume des notes
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Groupe de volumes
      community.general.lvg:
        vg: vg_cours
        pvs: /dev/vdb
```

Jouez le playbook deux fois, puis lisez `vgs vg_cours` et `pvs`.

<details><summary>Réponse</summary>

Le premier passage répond `changed`, le second `ok`. `pvs` montre `/dev/vdb`
dans `vg_cours` : le module a préparé le disque en volume physique, puis créé
le groupe. `vgs` affiche un groupe d'environ 5 GiB, entièrement libre
(colonne `VFree`).

</details>

## Exercice 2 : un volume logique de 512 Mio

Ajoutez une tâche `community.general.lvol` qui crée le volume `lv_notes` dans
`vg_cours`. Complétez la taille :

```yaml
    - name: Volume logique
      community.general.lvol:
        vg: vg_cours
        lv: lv_notes
        size: ???
```

Avant de jouer le playbook deux fois, notez ce que le second passage
répondra. Lisez ensuite `lvs vg_cours`.

<details><summary>Réponse</summary>

`size: 512m`. Le second passage répond `ok` : la taille demandée est celle du
volume. `lvs` affiche `512.00m`, et `vgs` une réserve libre réduite d'autant.

</details>

## Exercice 3 : formater et monter

Ajoutez deux tâches : `community.general.filesystem` qui formate
`/dev/vg_cours/lv_notes` en ext4, et `ansible.posix.mount` qui le monte sur
`/srv/notes` avec `state: mounted`. Jouez le playbook deux fois, puis lisez
`df -h /srv/notes`.

<details><summary>Réponse</summary>

```yaml
    - name: Système de fichiers
      community.general.filesystem:
        dev: /dev/vg_cours/lv_notes
        fstype: ext4

    - name: Montage
      ansible.posix.mount:
        path: /srv/notes
        src: /dev/vg_cours/lv_notes
        fstype: ext4
        state: mounted
```

`df` affiche environ 488 Mo : ext4 garde une partie des 512 Mio pour ses
propres structures. Le second passage répond `ok` sur les quatre tâches.

</details>

## Exercice 4 : agrandir le volume

Le volume est trop petit. Passez `size:` à `1g` et jouez le playbook. Avant de
lire l'état, notez ce que `lvs` et `df` afficheront.

<details><summary>Réponse</summary>

`lvs` affiche `1024.00m`, mais `df` affiche toujours environ 488 Mo. `lvol` a
agrandi le volume logique, pas le système de fichiers qu'il porte : l'espace
ajouté existe, mais ext4 ne le voit pas.

</details>

Ajoutez `resizefs: true` à la tâche `lvol`, sans changer la taille, et jouez
le playbook. Lisez `df`.

<details><summary>Réponse</summary>

Rien ne change : la tâche répond `ok`, et `df` affiche toujours environ
488 Mo. `lvol` n'agrandit le système de fichiers qu'au moment où il agrandit le
volume. Ici, le volume a déjà la bonne taille, donc il n'a rien à faire.

</details>

Pour rattraper un système de fichiers resté petit, c'est
`community.general.filesystem` qui sert. Ajoutez `resizefs: true` à sa tâche,
jouez le playbook deux fois et lisez `df`. Le premier passage répond `changed`
sur cette tâche, le second `ok`. `df` affiche environ 991 Mo, et le volume est
resté monté pendant l'opération.

## Exercice 5 : une taille relative

`lvol` accepte aussi une taille relative. Passez `size:` à `+256m`, avec
`resizefs: true`. Avant de jouer le playbook deux fois, notez la taille que
`lvs` affichera après chaque passage.

<details><summary>Réponse</summary>

`1280.00m` après le premier passage, `1536.00m` après le second : chaque
passage ajoute 256 Mio, et répond `changed`. Une taille relative n'est pas
idempotente. Dans un playbook que l'on rejoue, écrivez la taille finale.

</details>

Passez `size:` à `2g`, toujours avec `resizefs: true`, et jouez le playbook
deux fois : `changed`, puis `ok`. `df` affiche environ 2 Go.

## Exercice 6 : réduire

Passez `size:` à `1g` et jouez le playbook. Notez le message, puis lisez
`lvs`.

<details><summary>Réponse</summary>

La tâche échoue avec `Sorry, no shrinking of lv_notes without force=true.`,
et le volume garde ses 2 Gio. Le module refuse de réduire sans `force: true`,
parce qu'un système de fichiers plus grand que son volume perd des données.
Ne forcez pas : xfs ne se réduit pas du tout, et ext4 ne se réduit que démonté.
Remettez `size: 2g`.

</details>

## Exercice 7 : défaire la chaîne

Remplacez toutes les tâches par une seule, qui retire le volume logique :

```yaml
    - name: Volume logique retiré
      community.general.lvol:
        vg: vg_cours
        lv: lv_notes
        state: absent
```

Jouez le playbook. Ajoutez `force: true` et jouez-le de nouveau. Notez les deux
messages.

<details><summary>Réponse</summary>

Sans `force:`, le module répond `Sorry, no removal of logical volume lv_notes
without force=true.` Avec `force: true`, LVM refuse à son tour :
`Logical volume vg_cours/lv_notes contains a filesystem in use.` Le volume est
encore monté, et LVM ne retire pas un volume en service.

</details>

Défaites la chaîne dans l'ordre inverse de la construction : démonter et
retirer la ligne fstab (`ansible.posix.mount`, `state: absent`), retirer le
volume (`lvol`, `state: absent`, `force: true`), puis le groupe (`lvg`,
`state: absent`). Jouez le playbook deux fois : `changed` sur les trois
tâches, puis `ok`. Lisez enfin `pvs` : `/dev/vdb` est toujours un volume
physique, sans groupe. Retirer le groupe ne touche pas au disque. Le module
`community.general.lvm_pv`, avec `device: /dev/vdb` et `state: absent`, lui
retire sa marque LVM.

## Nettoyage

```bash
dsoxlab clean modules-rhel-lvm-storage
```

Le nettoyage démonte, retire les lignes fstab du lab, supprime volumes,
groupes et volume physique, puis rend `/dev/vdb` vierge.

## À retenir

- `lvg` avec `pvs:` prépare les disques en volumes physiques et crée le
  groupe, en une tâche. Sur un disque qui porte déjà un système de fichiers,
  il l'écrase sans prévenir.
- `lvol` agrandit le volume. Le système de fichiers ne suit que si
  `resizefs: true` est là au moment de l'agrandissement. Sinon,
  `filesystem` avec `resizefs: true` le rattrape.
- Une taille absolue (`2g`) est idempotente. Une taille relative (`+256m`)
  ajoute à chaque passage.
- Réduire ou supprimer un volume exige `force: true`, et LVM refuse encore
  de retirer un volume monté.
- On défait dans l'ordre inverse : montage, volume, groupe, puis volume
  physique.

## Questions de réflexion

1. Pourquoi laisser de la place libre dans le groupe, au lieu de donner tout
   le disque au premier volume ?
2. Un playbook construit la chaîne entière sur un disque neuf. Pourquoi
   `--check` échoue-t-il sur la tâche `lvol`, alors que le vrai passage
   réussit ?

<details><summary>Réponses</summary>

1. La place libre du groupe, c'est la marge de croissance. Un volume qui
   manque de place grandit à chaud en une tâche, tant que le groupe en a. Si
   le premier volume a tout pris, il faut ajouter un disque au groupe avant
   de pouvoir agrandir quoi que ce soit.
2. En `--check`, `lvg` annonce `changed` mais ne crée pas le groupe. La tâche
   `lvol` cherche ensuite un groupe qui n'existe pas, et échoue avec
   `Volume group vg_cours does not exist.` Au vrai passage, le groupe existe
   quand `lvol` s'exécute.

</details>

## Challenge final

```bash
dsoxlab challenge modules-rhel-lvm-storage
```

Remettez d'abord `/dev/vdb` à blanc :

```bash
dsoxlab reset modules-rhel-lvm-storage
```

Le challenge demande d'écrire `challenge/solution.yml` à partir d'un fichier
vide. Validation :

```bash
pytest -v labs/modules-rhel/lvm-storage/challenge/tests/
```

## Pour aller plus loin

- `size: 100%FREE` donne au volume toute la place libre du groupe. Au passage
  suivant, la place libre vaut zéro, et la tâche échoue avec `Sorry, no
  shrinking of lv_notes to 0 permitted.` Préférez une taille absolue, ou
  `100%VG`, qui répond `ok` au passage suivant.
- `lvg` accepte plusieurs disques dans `pvs:`. Retirer un disque de la liste
  le sort du groupe, mais seulement s'il ne porte aucune donnée : sinon
  `vgreduce` refuse avec `still in use`.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/lvm-storage/lab.yml
ansible-lint --profile production labs/modules-rhel/lvm-storage/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
