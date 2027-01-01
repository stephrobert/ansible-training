# Lab: LVM with `lvg`, `lvol`, `filesystem` and `mount`

> **Standalone lab.** Prerequisite: `ansible-galaxy collection install -r requirements.yml --no-deps`
> (from the repository root). The secondary disk **`/dev/vdb`** (5 GiB) of
> **db1.lab** is provisioned by the lab infrastructure.

## Reminder

[**LVM with Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/lvm-storage/) (in French)

LVM stacks three levels. The physical volume (PV) is a disk or partition
prepared for LVM. The volume group (VG) pools one or more PVs into a reserve of
space. The logical volume (LV) is carved out of that reserve: it is the one you
format and mount, and it can grow as long as the group has room.

Four modules cover the chain:

- `community.general.lvg` creates the group, and prepares the disks listed in
  `pvs:` as physical volumes along the way;
- `community.general.lvol` creates, grows or removes a logical volume;
- `community.general.filesystem` formats the volume, and can grow the
  filesystem;
- `ansible.posix.mount` mounts it and writes its line in `/etc/fstab`.

## Objectives

By the end of this lab, you will know how to:

1. Build a volume group and a logical volume on a blank disk.
2. Format and mount that volume.
3. Grow the volume and its filesystem without unmounting.
4. Write a size that stays idempotent.
5. Understand why shrinking or removing is refused, and take the chain apart
   in the right order.

## Setup

`dsoxlab run modules-rhel-lvm-storage` runs the lab's `setup.yaml`, which
leaves `/dev/vdb` blank. Check:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

Write your playbooks in `labs/modules-rhel/lvm-storage/lab.yml`. Three commands
read the state, at each level of the chain:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "vgs vg_cours"
ansible db1.lab -b -m ansible.builtin.command -a "lvs vg_cours"
ansible db1.lab -b -m ansible.builtin.command -a "df -h /srv/notes"
```

## Exercise 1: the volume group

```yaml
---
- name: Notes volume
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Volume group
      community.general.lvg:
        vg: vg_cours
        pvs: /dev/vdb
```

Run the playbook twice, then read `vgs vg_cours` and `pvs`.

<details><summary>Answer</summary>

The first run reports `changed`, the second `ok`. `pvs` shows `/dev/vdb` in
`vg_cours`: the module prepared the disk as a physical volume, then created the
group. `vgs` shows a group of about 5 GiB, all of it free (the `VFree` column).

</details>

## Exercise 2: a 512 MiB logical volume

Add a `community.general.lvol` task that creates the `lv_notes` volume in
`vg_cours`. Fill in the size:

```yaml
    - name: Logical volume
      community.general.lvol:
        vg: vg_cours
        lv: lv_notes
        size: ???
```

Before running the playbook twice, write down what the second run will report.
Then read `lvs vg_cours`.

<details><summary>Answer</summary>

`size: 512m`. The second run reports `ok`: the requested size is the size of
the volume. `lvs` shows `512.00m`, and `vgs` a free reserve reduced by as much.

</details>

## Exercise 3: format and mount

Add two tasks: `community.general.filesystem`, which formats
`/dev/vg_cours/lv_notes` as ext4, and `ansible.posix.mount`, which mounts it on
`/srv/notes` with `state: mounted`. Run the playbook twice, then read
`df -h /srv/notes`.

<details><summary>Answer</summary>

```yaml
    - name: Filesystem
      community.general.filesystem:
        dev: /dev/vg_cours/lv_notes
        fstype: ext4

    - name: Mount
      ansible.posix.mount:
        path: /srv/notes
        src: /dev/vg_cours/lv_notes
        fstype: ext4
        state: mounted
```

`df` shows about 488 MB: ext4 keeps part of the 512 MiB for its own
structures. The second run reports `ok` on all four tasks.

</details>

## Exercise 4: growing the volume

The volume is too small. Change `size:` to `1g` and run the playbook. Before
reading the state, write down what `lvs` and `df` will show.

<details><summary>Answer</summary>

`lvs` shows `1024.00m`, but `df` still shows about 488 MB. `lvol` grew the
logical volume, not the filesystem it carries: the added space exists, but ext4
does not see it.

</details>

Add `resizefs: true` to the `lvol` task, without changing the size, and run the
playbook. Read `df`.

<details><summary>Answer</summary>

Nothing changes: the task reports `ok`, and `df` still shows about 488 MB.
`lvol` only grows the filesystem at the moment it grows the volume. Here, the
volume already has the right size, so it has nothing to do.

</details>

To catch up a filesystem that stayed small, use `community.general.filesystem`.
Add `resizefs: true` to its task, run the playbook twice and read `df`. The
first run reports `changed` on that task, the second `ok`. `df` shows about
991 MB, and the volume stayed mounted during the operation.

## Exercise 5: a relative size

`lvol` also accepts a relative size. Change `size:` to `+256m`, with
`resizefs: true`. Before running the playbook twice, write down the size `lvs`
will show after each run.

<details><summary>Answer</summary>

`1280.00m` after the first run, `1536.00m` after the second: each run adds
256 MiB, and reports `changed`. A relative size is not idempotent. In a
playbook you run again, write the final size.

</details>

Change `size:` to `2g`, still with `resizefs: true`, and run the playbook
twice: `changed`, then `ok`. `df` shows about 2 GB.

## Exercise 6: shrinking

Change `size:` to `1g` and run the playbook. Write down the message, then read
`lvs`.

<details><summary>Answer</summary>

The task fails with `Sorry, no shrinking of lv_notes without force=true.`, and
the volume keeps its 2 GiB. The module refuses to shrink without
`force: true`, because a filesystem larger than its volume loses data. Do not
force it: xfs cannot shrink at all, and ext4 only shrinks unmounted. Set
`size: 2g` back.

</details>

## Exercise 7: taking the chain apart

Replace all the tasks with a single one, which removes the logical volume:

```yaml
    - name: Logical volume removed
      community.general.lvol:
        vg: vg_cours
        lv: lv_notes
        state: absent
```

Run the playbook. Add `force: true` and run it again. Write down both messages.

<details><summary>Answer</summary>

Without `force:`, the module answers `Sorry, no removal of logical volume
lv_notes without force=true.` With `force: true`, LVM refuses in turn:
`Logical volume vg_cours/lv_notes contains a filesystem in use.` The volume is
still mounted, and LVM does not remove a volume in use.

</details>

Take the chain apart in the reverse order of the build: unmount and remove the
fstab line (`ansible.posix.mount`, `state: absent`), remove the volume
(`lvol`, `state: absent`, `force: true`), then the group (`lvg`,
`state: absent`). Run the playbook twice: `changed` on all three tasks, then
`ok`. Finally read `pvs`: `/dev/vdb` is still a physical volume, with no group.
Removing the group does not touch the disk. The `community.general.lvm_pv`
module, with `device: /dev/vdb` and `state: absent`, removes its LVM label.

## Cleanup

```bash
dsoxlab clean modules-rhel-lvm-storage
```

Cleanup unmounts, removes the lab's fstab lines, deletes volumes, groups and
physical volume, then leaves `/dev/vdb` blank.

## Key points

- `lvg` with `pvs:` prepares the disks as physical volumes and creates the
  group, in one task. On a disk that already carries a filesystem, it
  overwrites it without warning.
- `lvol` grows the volume. The filesystem only follows if `resizefs: true` is
  there at the moment of growth. Otherwise, `filesystem` with `resizefs: true`
  catches it up.
- An absolute size (`2g`) is idempotent. A relative size (`+256m`) adds on
  every run.
- Shrinking or removing a volume requires `force: true`, and LVM still refuses
  to remove a mounted volume.
- You take things apart in reverse order: mount, volume, group, then physical
  volume.

## Questions to think about

1. Why leave free space in the group, instead of giving the whole disk to the
   first volume?
2. A playbook builds the whole chain on a new disk. Why does `--check` fail on
   the `lvol` task, when the real run succeeds?

<details><summary>Answers</summary>

1. The free space of the group is the room to grow. A volume that runs out of
   space grows online in one task, as long as the group has room. If the first
   volume took everything, you must add a disk to the group before you can
   grow anything.
2. In `--check`, `lvg` reports `changed` but does not create the group. The
   `lvol` task then looks for a group that does not exist, and fails with
   `Volume group vg_cours does not exist.` On the real run, the group exists
   when `lvol` runs.

</details>

## Final challenge

```bash
dsoxlab challenge modules-rhel-lvm-storage
```

First reset `/dev/vdb` to blank:

```bash
dsoxlab reset modules-rhel-lvm-storage
```

The challenge asks you to write `challenge/solution.yml` from an empty file.
Validation:

```bash
pytest -v labs/modules-rhel/lvm-storage/challenge/tests/
```

## Going further

- `size: 100%FREE` gives the volume all the free space of the group. On the
  next run, the free space is zero, and the task fails with `Sorry, no
  shrinking of lv_notes to 0 permitted.` Prefer an absolute size, or
  `100%VG`, which reports `ok` on the next run.
- `lvg` accepts several disks in `pvs:`. Removing a disk from the list takes it
  out of the group, but only if it holds no data: otherwise `vgreduce` refuses
  with `still in use`.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/lvm-storage/lab.yml
ansible-lint --profile production labs/modules-rhel/lvm-storage/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file follows
the rules of the chosen profile.
