# Give the app a dedicated volume that comes back after a reboot

## The situation

The application on **db1.lab** writes its data straight onto the root
filesystem, and one runaway log already filled the disk and stopped the system.
It needs its own space, isolated, but the physical disk is weeks away from
delivery. An image file mounted as a volume buys the isolation now, without
waiting for hardware. The real requirement is the one everyone forgets: a
volume mounted by hand disappears at the next reboot, and the app restarts
writing onto the root filesystem without a word.

Your mission:

1. On **db1.lab**, create the **100 MB image file** in a way that a second run
   will not recreate, then **format it in ext4**.
2. **Mount the image and register it in `/etc/fstab`** in one step.
3. Harden the volume: it must carry **no device files and no setuid
   binaries**, and must not write the access date on every read.
4. Prove the persistence: the volume comes back after a reboot.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-mount/ (in French)

## Challenge: an image volume that survives a reboot

### Task

Write `challenge/solution.yml`, which brings **db1.lab** to this state:

1. `/opt/lab-disk.img` is a file of about 100 MB that carries an ext4
   filesystem.
2. This file is mounted on `/mnt/lab-data`. In `/etc/fstab`, the
   `/mnt/lab-data` line names the file itself, with the ext4 type.
3. On this volume, device files have no effect, setuid bits are ignored, and
   the access date is not written on every read. These three settings are
   active now, and written in the fstab line.
4. After a reboot of db1, the volume is mounted again, with the same settings.
5. A second run of the playbook answers `changed: 0`.

> 🎯 **No skeleton here, on purpose.** You start from an empty file, as in the
> EX294. The course showed you the `mount` module on another volume: here, it
> is up to you to find the options.

### Success criteria

- `findmnt /mnt/lab-data` shows the volume as ext4, with its three settings.
- The `/mnt/lab-data` line of `/etc/fstab` names `/opt/lab-disk.img`.
- After a reboot, `findmnt` shows the same thing.
- The second run answers `changed: 0`.

### 🧩 Stuck?

```bash
dsoxlab hint modules-rhel-mount
```

The hints are progressive and **cost points**: the first one points the way,
the last one unblocks you.

### 🧪 Automated validation

> ⏱️ **One test reboots db1** (about 90 s). It is marked `slow`, and it is there
> on purpose: persistence after a reboot is the trap that fails RHCSA and RHCE
> candidates, and reading the configuration file proves nothing about it. While
> you experiment, you can leave it out:
>
> ```bash
> pytest -m 'not slow' labs/modules-rhel/mount/challenge/tests/
> ```
>
> Run the full suite at least once before calling the challenge done.

```bash
pytest -v labs/modules-rhel/mount/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-rhel-mount
```
