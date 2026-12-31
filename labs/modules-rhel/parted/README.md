# Lab: the `parted` module (partitioning a disk)

> **Destructive lab.** It wipes the secondary disk `/dev/vdb` of db1.lab.
> Never run these playbooks against a disk that holds data.
>
> **Self-contained lab.** Prerequisite: `ansible-galaxy collection install -r requirements.yml --no-deps`
> (from the repo root). The **`/dev/vdb`** secondary disk (5 GiB) of
> **db1.lab** is provisioned by the lab infrastructure.

## Recap

[**Ansible parted module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-parted/) (in French)

`community.general.parted` creates, removes and inspects the partitions of a
disk, with an MBR (`msdos`) or GPT table. A partition is described by its
number (`number:`), its bounds (`part_start:`, `part_end:`) and the disk's
table (`label:`). The module compares what exists with what you ask for: run
again, it does not recreate a partition that is already there. It is the step
before `community.general.filesystem` or `community.general.lvg`.

## Objectives

By the end of this lab, you will be able to:

1. Create a named GPT partition.
2. Explain why `label:` must appear on every task.
3. Chain partitions without gaps or overlaps.
4. Set flags (`lvm`, `esp`) and read the ones `parted` shows.
5. Inspect the table without changing anything.

## Setup

`dsoxlab run modules-rhel-parted` runs the lab's `setup.yaml`, which leaves
`/dev/vdb` blank: no partition, no signature, no LVM volume, no `fstab` entry.
Check:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk /dev/vdb"
```

Write your playbooks in `labs/modules-rhel/parted/lab.yml`. One command is
enough to read the table:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "parted -s /dev/vdb unit MiB print"
```

## Exercise 1: a named GPT partition

```yaml
---
- name: Partition the secondary disk
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Partition 1, 1 GiB, named data
      community.general.parted:
        device: /dev/vdb
        number: 1
        state: present
        label: gpt
        part_end: 1GiB
        name: data
```

Run the playbook twice, then read the table. The first run reports `changed`,
the second `ok`. `parted` shows `Partition Table: gpt` and a partition `1`
named `data`. Without `part_start:`, the partition starts at the beginning of
the disk: `parted` aligns it on the first MiB.

## Exercise 2: the task that wipes the table

A colleague adds this task to create the second partition. Before running it,
write down what `parted print` will show afterwards.

```yaml
    - name: Partition 2, from 1 GiB to 3 GiB
      community.general.parted:
        device: /dev/vdb
        number: 2
        state: present
        part_start: 1GiB
        part_end: 3GiB
```

Run the playbook, read the table, then find the cause.

<details><summary>Answer</summary>

The table is now `msdos` and only holds partition 2: the `data` partition is
gone. The task has no `label:`, and the module then defaults to `msdos`. Since
the disk is GPT, it writes a new `msdos` table, which wipes the existing
partitions. The task reports `changed`, with no error and no warning.

Add `label: gpt` to this task, then run the whole playbook again: the module
recreates a GPT table, partition 1, then partition 2. On a real server, the
data of partition 1 would be lost.

</details>

## Exercise 3: a partition for LVM

Complete the partition 2 task so that it carries the `lvm` flag. The `flags:`
option takes a list.

```yaml
    - name: Partition 2, from 1 GiB to 3 GiB, for LVM
      community.general.parted:
        device: /dev/vdb
        number: 2
        state: present
        label: gpt
        part_start: 1GiB
        part_end: 3GiB
        ???
```

Run the playbook twice. The second run must report `ok`. The `Flags` column of
`parted print` shows `lvm` on partition 2.

<details><summary>A solution</summary>

```yaml
        flags: [lvm]
```

</details>

## Exercise 4: the flags of an EFI partition

Add a partition 3, from 3 GiB to the end of the disk (`100%`), named
`efi-test`, with `flags: [esp]`. Before running the playbook, write down what
the `Flags` column will show for it.

<details><summary>Answer</summary>

The column shows `boot, esp`. On a GPT table, `boot` and `esp` are the same
flag: `parted` always shows them together, whether you asked for one, the
other or both. Writing `flags: [boot, esp]` on this partition changes nothing,
and the task reports `ok`.

On an `msdos` table it is different: `boot` marks the active partition and
there is no flag called `esp`.

</details>

## Exercise 5: inspect without changing anything

Without `state:`, the module only reads the table. Complete the `debug` task
so that it shows only the number and the flags of each partition.

```yaml
    - name: Read the /dev/vdb table
      community.general.parted:
        device: /dev/vdb
        unit: MiB
      register: vdb_info

    - name: Numbers and flags
      ansible.builtin.debug:
        msg: "{{ ??? }}"
```

Each item of `vdb_info.partitions` holds, among others, `num`, `begin`, `end`,
`size`, `name` and `flags`.

<details><summary>A solution</summary>

```yaml
        msg: "{{ vdb_info.partitions | items2dict(key_name='num', value_name='flags') }}"
```

A loop over `vdb_info.partitions` with `item.num` and `item.flags` works too.

</details>

## Exercise 6: removing a flag

You want to remove the `lvm` flag from partition 2. You replace `flags: [lvm]`
with `flags: []`. Before running the playbook, write down the result you
expect, then check.

<details><summary>Answer</summary>

The task reports `ok` and the `lvm` flag stays. Removing the `flags:` option
does not remove it either. The module leaves existing flags alone when the
list is empty or missing. To remove a flag, go through `parted` itself:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "parted -s /dev/vdb set 2 lvm off"
```

</details>

## Cleanup

```bash
dsoxlab clean modules-rhel-parted
```

The cleanup wipes the partition table of `/dev/vdb`.

## Key points

- `label:` on **every** task of the module: without it, a GPT table is
  replaced by an empty `msdos` table.
- The next partition starts where the previous one ends (`part_start:` equal
  to the previous `part_end:`), and `100%` takes the rest of the disk.
- `flags:` is a list. On GPT, `boot` and `esp` are the same flag.
- The module adds flags, it does not remove them with an empty list.
- Without `state:`, the module reads the table and returns it in `partitions`.

## Questions to think about

1. Why is `part_end: 100%` safer than a fixed size for the last partition,
   when the same playbook runs on disks of different sizes?
2. An `ansible.builtin.command: parted -s /dev/vdb mkpart ...` task does the
   same job on the first run. What happens on the second?

## Final challenge

```bash
dsoxlab challenge modules-rhel-parted
```

The challenge asks you to write `challenge/solution.yml` from an empty file.
Validation:

```bash
pytest -v labs/modules-rhel/parted/challenge/tests/
```

## Going further

- `check_mode: true` with `--diff` shows what the module would do without
  applying anything.
- `resize: true` grows an existing partition when `part_end:` increases.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/parted/lab.yml
ansible-lint --profile production labs/modules-rhel/parted/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file
follows the rules of the chosen profile.
