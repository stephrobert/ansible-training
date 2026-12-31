# Lab: the `filesystem` module (create a filesystem, then use it)

> **Standalone lab.** Prerequisites: the lab VMs answer the Ansible ping, and
> the `community.general` and `ansible.posix` collections are installed
> (`ansible-galaxy collection install -r requirements.yml --no-deps` from the
> root of the repository).
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```

## Reminder

[**Ansible filesystem module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-filesystem/) (in French)

`community.general.filesystem` creates a filesystem (`ext4`, `xfs`, `btrfs`,
`swap`…) on a partition, a logical volume or a plain file. It comes after
partitioning and before mounting. Before writing, it reads the type returned by
`blkid`: when the device already holds another filesystem, it refuses without
`force: true`. It sees nothing else. A whole disk split into partitions has no
type of its own: `filesystem` with `dev: /dev/vdb` erases its partition table,
and everything the partitions held, even without `force`. Always target the
partition (`/dev/vdb1`), never the disk.

A filesystem is useless until it is mounted. Mounting is done with
`ansible.posix.mount`, which also writes the `/etc/fstab` line read at boot. A
swap is not mounted: it is activated with `swapon`, and its `/etc/fstab` line
has `none` as its mount point.

## Objectives

By the end of this lab, you will know how to:

1. Create a filesystem and check its type.
2. Predict what `force: true` does, and why it never stays in a playbook.
3. Mount a filesystem and add it to `/etc/fstab` in one task.
4. Format, activate and register a swap without breaking idempotence.
5. Prove with a reboot that the mount and the swap come back on their own.

## Preparation

Everything happens on **db1.lab**. `dsoxlab run modules-rhel-filesystem`
splits its second disk `/dev/vdb` in two: `/dev/vdb1` (1 GiB) and `/dev/vdb2`
(the rest). Both partitions are kept for the challenge: the course does not
touch them. It works on two files in `/var/tmp`, which the module handles like
disks.

Write your playbooks in `labs/modules-rhel/filesystem/lab.yml`, and run them
from the root of the repository:

```bash
ansible-playbook labs/modules-rhel/filesystem/lab.yml
```

## Exercise 1: read the state of the disk

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

```text
NAME   FSTYPE FSVER LABEL UUID FSAVAIL FSUSE% MOUNTPOINTS
vdb
├─vdb1
└─vdb2
```

The `FSTYPE` column is empty: the partitions exist, but carry no filesystem.
`swapon --show` returns nothing either: db1 has no active swap.

## Exercise 2: a filesystem inside an image file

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

`community.general.filesize` creates a file of the requested size.
`filesystem` writes an ext4 into it, as it would on a partition. Run the
playbook twice: the first run shows `changed=2`, the second `changed=0`. Check
the type:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "blkid /var/tmp/essai.img"
```

```text
/var/tmp/essai.img: UUID="8d1bf0b7-669e-45f2-8a47-75087f8c7fed" TYPE="ext4"
```

Your UUID will differ: it is drawn at random on each creation.

## Exercise 3: change the type, and the `force` trap

Replace `ext4` with `xfs` in the second task, then run the playbook.

<details><summary>Answer</summary>

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "err": "", "msg": "'/var/tmp/essai.img' is already used as ext4, use force=true to overwrite", "rc": 0}
```

The module refuses: changing the type erases everything the file holds. It only
does it when asked explicitly.

</details>

Add `force: true` to the task, run the playbook, then run `blkid` again:
`TYPE="xfs"`. Before you run the same playbook again, write down what it will
show for the second task, and whether the UUID will change.

<details><summary>Answer</summary>

`changed` on every run, and a new UUID every time. With `force: true`, the
module recreates the filesystem even when the type is already right: whatever
it held is lost, on every run.

</details>

Remove `force: true` and run again: `changed=0`. `force` is for one deliberate
conversion. Left in a playbook, it erases the data on every run.

## Exercise 4: mount, and add to `/etc/fstab`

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

Run it, then run these two commands. Write down first what you expect from
each:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep essai /etc/fstab"
ansible db1.lab -b -m ansible.builtin.command -a "findmnt /mnt/essai"
```

<details><summary>Answer</summary>

```text
/var/tmp/essai.img /mnt/essai xfs defaults 0 0
```

The line is in `/etc/fstab`, but `findmnt` fails (`rc=1`): nothing is mounted.
`state: present` only writes the `/etc/fstab` line. The mount would only happen
at the next boot.

</details>

Change the state so the mount happens right away, without losing the
`/etc/fstab` line. Run twice, then run `findmnt` again.

<details><summary>A solution</summary>

`state: mounted` mounts the filesystem, creates the mount point if it is
missing and writes the `/etc/fstab` line. The second run shows `changed=0`.

```text
TARGET     SOURCE     FSTYPE OPTIONS
/mnt/essai /dev/loop0 xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

`SOURCE` is `/dev/loop0`: to mount a file, `mount` attaches it to a loop
device. On a partition, you would see the partition itself.

</details>

## Exercise 5: a swap file

A swap takes three steps: format it, activate it, add it to `/etc/fstab`.
Start with the simplest part:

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

The `0600` mode matters: process memory is copied into this file. On a
world-readable file, `mkswap` and `swapon` print
`insecure permissions 0644, 0600 suggested`, then activate the swap anyway.

No module activates a swap. Add a task that runs `swapon /var/tmp/essai.swap`
with `ansible.builtin.command`, run the playbook twice, and look at the second
run.

<details><summary>Answer</summary>

```text
fatal: [db1.lab]: FAILED! => {"changed": true, "cmd": ["swapon", "/var/tmp/essai.swap"], ... "stderr": "swapon: /var/tmp/essai.swap: swapon failed: Device or resource busy" ...}
```

The first run activates the swap. The second runs `swapon` again on a swap
that is already active, and it refuses. A command does not know whether its
work is already done: you have to tell it.

</details>

Make `swapon` run only when the swap is not active yet. First read the list of
active swaps with `swapon --show=NAME --noheadings`, keep the result with
`register:`, then put a `when:` condition on the activation.

<details><summary>A solution</summary>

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

Reading changes nothing, hence `changed_when: false`. Activation, when it
happens, does change something: `changed_when: true` says so, and keeps
ansible-lint happy. On the second run, the task is `skipping`.

</details>

The swap still has to go into `/etc/fstab`. Add an `ansible.posix.mount` task
with `src:`, `fstype: swap`, the mount point `none` and a state that writes the
line **without** trying to mount anything.

<details><summary>A solution</summary>

```yaml
    - name: Inscrire le swap dans fstab
      ansible.posix.mount:
        src: /var/tmp/essai.swap
        path: none
        fstype: swap
        state: present
```

`state: mounted` makes no sense here: a swap is not mounted on a directory.
`state: present` writes the line, and that line activates the swap at boot.

</details>

Run the whole playbook twice. The second run shows `changed=0`. Check:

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

## Exercise 6: proof by reboot

A line in `/etc/fstab` proves nothing: one typo, one wrong UUID, and the
machine boots without the mount. Reboot db1:

```bash
ansible db1.lab -b -m ansible.builtin.reboot
```

Then run `findmnt /mnt/essai` and `swapon --show` again. The mount and the swap
came back on their own, without Ansible running again. That is the only proof
that counts. The challenge does it too: one of its tests reboots db1.

## Cleanup

Remove the course experiments before the challenge. This playbook undoes the
exercises in reverse order:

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

`state: absent` unmounts, removes the `/etc/fstab` line and deletes the mount
point. A second run shows `changed=0`.

## Key takeaways

- `filesystem` creates a filesystem on a partition, a logical volume or a file.
  It refuses to change an existing type without `force: true`.
- `force: true` recreates the filesystem on every run: it never stays in a
  playbook.
- `ansible.posix.mount` with `state: mounted` mounts and writes `/etc/fstab` in
  one task; `state: present` only writes the line.
- A swap is formatted with `filesystem` (`fstype: swap`), activated with
  `swapon` under a condition, and registered with `path: none` and
  `state: present`.
- Only a reboot proves persistence.

## Questions to think about

1. A playbook keeps `force: true` on a database partition. What happens on the
   next run, and how could you have seen it coming in the playbook output?
2. Why does activating the swap take two tasks, when mounting takes only one?
3. Your swap is in `/etc/fstab` but not active. It will be at the next boot:
   why is that not enough for a server short of memory today?

## Final challenge

The brief is in [`challenge/README.md`](challenge/README.md).

## Going further

- `resizefs: true` grows the filesystem after the partition or logical volume
  under it has been grown.
- `opts:` passes options to `mkfs`, for example a label (`-L donnees`), which an
  `/etc/fstab` line can then point to with `LABEL=donnees`.
- The `modules-rhel-lvm-storage` lab puts a logical volume between the
  partition and the filesystem.

## Linting with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/filesystem/lab.yml
ansible-lint labs/modules-rhel/filesystem/challenge/solution.yml
```
