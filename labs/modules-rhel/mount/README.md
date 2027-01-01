# Lab: the `mount` module (fstab and mounts)

> **Standalone lab.** Prerequisite: `ansible-galaxy collection install -r requirements.yml --no-deps`
> (from the repository root). The secondary disk **`/dev/vdb`** (5 GiB) of
> **db1.lab** is provisioned by the lab infrastructure.

## Reminder

[**Ansible mount module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-mount/) (in French)

`ansible.posix.mount` handles two things at once: the line of a mount point in
`/etc/fstab`, and the live mount, the one `findmnt` shows. The `state:` option
decides which of the two the task touches. The main options are `path:` (the
mount point), `src:` (the device or file), `fstype:` (`xfs`, `ext4`…),
`opts:` (the mount options) and `state:`.

## Objectives

By the end of this lab, you will be able to:

1. Say what `present`, `mounted`, `unmounted` and `absent` do to fstab and to
   the live mount.
2. Name a volume by its UUID.
3. Change the options of a mounted volume, and know when the change applies.
4. Diagnose a busy volume that refuses to unmount.
5. Spot and remove an fstab line that would block the next boot.

## Setup

`dsoxlab run modules-rhel-mount` plays the lab's `setup.yaml`. It formats
`/dev/vdb` as xfs and removes from `/etc/fstab` the lines left by a previous
run. Check:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

Write your playbooks in `labs/modules-rhel/mount/lab.yml`. Three commands come
back in every exercise: they read the fstab line, the live mount and the
directory.

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep archives /etc/fstab"
ansible db1.lab -b -m ansible.builtin.command -a "findmnt /srv/archives"
ansible db1.lab -b -m ansible.builtin.command -a "ls -ld /srv/archives"
```

A command that finds nothing answers `FAILED` with `rc=1` or `rc=2`: that is an
answer, not a failure.

## Exercise 1: write to fstab without mounting

```yaml
---
- name: Mount the archives disk
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Archives volume
      ansible.posix.mount:
        path: /srv/archives
        src: /dev/vdb
        fstype: xfs
        state: present
```

Before playing the playbook, write down what the three setup commands will
answer. Play it, then check.

<details><summary>Answer</summary>

The line `/dev/vdb /srv/archives xfs defaults 0 0` is in fstab. Without
`opts:`, the module writes `defaults`. Nothing is mounted, and the
`/srv/archives` directory does not exist: `present` only touches fstab.

</details>

## Exercise 2: mount

Replace `present` with `mounted`. Write down what will change for the three
commands, then play the playbook twice.

<details><summary>Answer</summary>

The first run answers `changed`. The module creates the `/srv/archives`
directory and mounts the volume: `findmnt` shows `/dev/vdb` as `xfs`. The fstab
line does not change. The second run answers `ok`.

</details>

## Exercise 3: name the volume by its UUID

A name like `/dev/vdb` depends on the order in which the kernel discovers the
disks: add a disk, and it may point to another volume at the next boot. The
UUID is written inside the filesystem itself. Read it:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "blkid /dev/vdb"
```

Replace `src: /dev/vdb` with `src: UUID=` followed by the value you read.
Before playing the playbook, write down how many `/srv/archives` lines fstab
will hold, then check.

<details><summary>Answer</summary>

Just one. The task answers `changed`: the module replaces the `/srv/archives`
line instead of adding one. It recognises a line by its mount point, not by its
source. The volume stays mounted, and `findmnt` still shows `/dev/vdb`, the name
the UUID points to.

Watch out: if `src:` pointed to another volume this time, the module would
rewrite the line without unmounting the old one. `findmnt` would still show the
old volume until the next boot.

</details>

## Exercise 4: add an option to a mounted volume

Add `opts: defaults,noatime` to the task. `noatime` avoids writing the last
access date on every read. Will the option be active right away, or only at the
next boot? Play the playbook, then read the active options:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "findmnt -no OPTIONS /srv/archives"
```

<details><summary>Answer</summary>

Right away. With `mounted`, when the fstab line changes, the module remounts
the volume with the new options: `findmnt` shows `noatime` instead of
`relatime`. It does so without unmounting, so without disturbing the files open
on the volume.

</details>

Now remove `noatime` (`opts: defaults`) and play the playbook. Read the active
options again.

<details><summary>Answer</summary>

The task answers `changed` and the fstab line only carries `defaults`. But
`findmnt` still shows `noatime`. Remounting with `defaults` does not cancel an
option that is already active: the volume only gets `relatime` back on a real
mount, after an unmount or at the next boot. Exercise 5 does that.

</details>

## Exercise 5: unmount without touching fstab

Switch the task to `state: unmounted`. Write down what the three commands will
answer, then play the playbook.

<details><summary>Answer</summary>

The volume is no longer mounted, but its fstab line is still there, and so is
the directory. `unmounted` only touches the live mount: at the next boot, the
volume would come back.

</details>

Switch the task back to `state: mounted` and play it. Read the active options:
they come from the fstab line, and `noatime` is gone.

## Exercise 6: a busy volume

A program works in `/srv/archives`. This command simulates it: it starts, in
the background on db1, a ten-minute `sleep` whose working directory is
`/srv/archives`.

```bash
ansible db1.lab -b -B 600 -P 0 -m ansible.builtin.command -a "chdir=/srv/archives sleep 600"
```

Switch the task to `state: absent`. Play the playbook once, then a second time.
After each run, launch the three commands.

<details><summary>Answer</summary>

The first run fails: `umount` answers `target is busy`. Yet the fstab line is
gone: the module removed it before trying to unmount. The volume itself is
still mounted.

The second run answers `ok`, and the volume is still mounted. For the module,
the `absent` state is read in fstab, and the line is no longer there. An `ok`
does not prove that the volume is unmounted: only `findmnt` tells.

</details>

Find out who keeps the volume busy:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "fuser -vm /srv/archives"
```

`fuser` writes the process numbers on one side and their names on the other:
Ansible first shows the numbers, on the line that starts with `kernel`, then the
table of names. You will find two processes: the `sleep`, and the Ansible
Python program that watches it. Stop both with `ansible.builtin.command` and
`kill`, followed by the numbers you read. Finally switch the task to
`state: unmounted` and play it: the unmount goes through.

> Never use `fuser -km` on a directory that is not mounted: it would then aim
> at the root filesystem, and kill every process on the machine.

## Exercise 7: a line that would block the boot

> ⚠️ **Do not reboot db1 during this exercise.** The line you are about to
> write points to a missing disk. Without the `nofail` option, it would send
> db1 to rescue mode at the next boot.

Add this task to the playbook. The `/dev/vdz` disk does not exist on db1.

```yaml
    - name: Volume of a disk not delivered yet
      ansible.posix.mount:
        path: /srv/perdu
        src: /dev/vdz1
        fstype: xfs
        state: present
```

Play the playbook. Then switch this task to `state: mounted` and play it again.
For each run, write down the task's answer and the content of the `/srv/perdu`
line in fstab. Also check whether the `/srv/perdu` folder exists.

<details><summary>Answer</summary>

With `present`, the task answers `changed`, without an error: the module writes
the line without checking that the disk exists. With `mounted`, the task fails:
`special device /dev/vdz1 does not exist`. The line stays in fstab. The
`/srv/perdu` folder does not exist: the module stopped before creating it.

</details>

At boot, systemd waits 90 seconds for each fstab volume. If one of them does
not show up and its line lacks the `nofail` option, the machine stops in rescue
mode (`emergency mode`): services do not start, and you need a console to
repair it. With `nofail`, the boot goes on without waiting for that volume.
systemd keeps looking for it for 90 seconds in the background, then gives up.

This command spots the line before a reboot does:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "findmnt --verify"
```

It reports `/srv/perdu` with `[E] unreachable on boot required target` and
`[W] unreachable source: /dev/vdz1`, and answers `FAILED`. The `[E]` error
comes from the missing folder. If `/srv/perdu` existed, only the `[W]` warnings
would remain, and the command would answer without an error. So read its
output, not only its return code. Switch the `/srv/perdu` task to
`state: absent`, play the playbook, then run `findmnt --verify` again: the line
is gone, and so are the error and the warnings.

## Cleanup

```bash
dsoxlab clean modules-rhel-mount
```

The cleanup unmounts the lab volumes, removes their lines from `/etc/fstab` and
wipes `/dev/vdb`.

## Key takeaways

- `present` writes the fstab line, `mounted` writes it and mounts,
  `unmounted` unmounts without touching fstab, `absent` unmounts and removes
  the line.
- The module recognises a line by its mount point (`path:`). Changing `src:`
  rewrites the line, without unmounting the old volume.
- With `mounted`, an added option applies right away. A removed option stays
  active until the next real mount.
- `absent` on a busy volume fails, but still removes the line. The next run
  answers `ok`: check with `findmnt`.
- `present` accepts a disk that does not exist. Without `nofail`, that line
  sends the machine to rescue mode at the next boot. `findmnt --verify` spots
  it beforehand: read its output, not only its return code.

## Reflection questions

1. You prepare the fstab of a server before its data disk is plugged in. Which
   `state:` and which option do you choose, and why?
2. Why is an `ok` from `state: absent` not enough to prove that a volume is
   unmounted?

## Final challenge

```bash
dsoxlab challenge modules-rhel-mount
```

First bring db1 back to its starting state:

```bash
dsoxlab reset modules-rhel-mount
```

The challenge asks you to write `challenge/solution.yml` from an empty file.
Validation:

```bash
dsoxlab check modules-rhel-mount
```

## Going further

- `state: ephemeral` mounts without ever writing to fstab: the mount is gone
  at the next boot.
- `state: remounted` remounts a volume with the options in `opts:`, without
  touching fstab. It answers `changed` on every run.
- `backup: true` keeps a dated copy of `/etc/fstab` before each change.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/mount/lab.yml
ansible-lint --profile production labs/modules-rhel/mount/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file
follows the rules of the chosen profile.
