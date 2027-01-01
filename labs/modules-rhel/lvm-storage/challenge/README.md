# Build storage that can grow without a maintenance window

## The situation

The last outage on **db1.lab** taught the lesson the hard way: the data
partition was full, and enlarging a raw partition meant unmounting, resizing
and praying. The architecture team settled the matter for the next volume, LVM,
precisely so tomorrow's growth costs one command instead of a Sunday night. The
spare disk is attached and raw. You build the whole chain from
**control-node.lab**, from the physical volume up to the mounted volume, on a
playbook the fleet will replay.

Your mission:

1. On **db1.lab**, turn the **spare disk into a physical volume** and pool it
   into a **volume group**, in the single step the dedicated module offers.
2. Carve a **logical volume** out of that group, leaving room in the pool for
   the growth this whole setup exists for.
3. **Format** the logical volume in xfs and **mount it through fstab**, with the
   option that spares the disk its access-time writes. A volume mounted by hand
   is gone at the next reboot, silently.
4. Confirm the second run reports **`changed: 0`**.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/lvm-storage/ (in French)

## Challenge: a complete LVM chain, mounted at boot

### Task

On **db1.lab**, the spare disk **`/dev/vdb`** (5 GiB) is blank. Write
`challenge/solution.yml`, which brings the machine to this state:

1. The whole of `/dev/vdb`, with no partition, is a physical volume of the
   **`lab_vg`** volume group.
2. The **`lab_lv`** logical volume is **1 GiB** in `lab_vg`. The rest of the
   group stays free.
3. `lab_lv` carries an **xfs** filesystem.
4. `lab_lv` is mounted on **`/mnt/lvm-data`**, without writing the access
   time on every read. This setting is active now, and written in the
   volume's `/etc/fstab` line.
5. After a reboot of db1, the volume is mounted again, with the same setting.
6. A second run of the playbook reports `changed: 0`.

> 🎯 **No skeleton here, on purpose.** You start from an empty file, as in the
> EX294. The lesson built the same chain with other names and another
> filesystem: here, you write it yourself.

### Success criteria

- `pvs` shows `/dev/vdb` in `lab_vg`, and `lvs lab_vg` shows `lab_lv` at
  1 GiB.
- `findmnt /mnt/lvm-data` shows `lab_lv` as xfs, with `noatime`.
- The `/mnt/lvm-data` line of `/etc/fstab` points at `lab_lv`, as xfs, with
  `noatime`.
- After a reboot, `findmnt` shows the same thing.
- The second run reports `changed: 0`.

### 🧩 Stuck?

```bash
dsoxlab hint modules-rhel-lvm-storage
```

Hints are progressive and **cost points**: the first one points you in a
direction, the last one unblocks you.

### 🧪 Automated validation

> ⏱️ **One test reboots db1** (about 90 s). It is marked `slow`, and it is
> there on purpose: persistence after a restart is the trap that fails RHCSA
> and RHCE candidates, and reading the config file proves nothing about it.
> While you iterate, you can leave it out:
>
> ```bash
> pytest -m 'not slow' labs/modules-rhel/lvm-storage/challenge/tests/
> ```
>
> Run the full suite at least once before considering the challenge done.

```bash
pytest -v labs/modules-rhel/lvm-storage/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-rhel-lvm-storage
```

Cleanup unmounts, removes the fstab line, deletes the logical volume, group and
physical volume, then leaves `/dev/vdb` blank.
