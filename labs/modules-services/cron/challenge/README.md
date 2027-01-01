# Put db1's scheduled maintenance back in order

## The situation

The nightly exports of **db1.lab** fill `/var/tmp/exports`, and nobody was
warned when the disk came close to full. The investigation found two causes.
`crond` was stopped during an intervention, and never started again. The old
purge job was called "Purge exports"; the DBA team now wants the name "Purge
des exports", and a purge at 3:30 am.

Your mission, from **control-node.lab**:

1. Give `crond` back, now and at the next boot.
2. Rewrite the `/etc/cron.d/maintenance-db` file with a recipient for the
   messages, the purge under its new name, and a disk space record.
3. Leave **no trace** of the old job: two purges running is one too many.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-cron/ (in French)

## Challenge: a clean maintenance file

### Task

On **db1.lab**, at the start: `crond` is stopped and disabled, and
`/etc/cron.d/maintenance-db` only holds the old job:

```text
#Ansible: Purge exports
0 4 * * * root find /var/tmp/exports -type f -mtime +7 -delete
```

Write `challenge/solution.yml`, which brings the machine to this state:

1. `crond` is started, and enabled at boot.
2. `/etc/cron.d/maintenance-db` carries the variable
   `MAILTO="dba@example.com"`.
3. A job named **`Purge des exports`** runs, as `root`, every night at
   **3:30 am**:

   ```text
   find /var/tmp/exports -type f -mtime +7 -delete
   ```

4. A job named **`Releve disque`** runs, as `root`, **every 15 minutes**:
   `/usr/bin/df -h /var`.
5. The file no longer holds the `#Ansible: Purge exports` marker, nor a second
   purge line.
6. A second run of the playbook reports `changed: 0`.

> 🎯 **No skeleton here, on purpose.** You start from an empty file. The course
> made the same moves on the crontab of `student` and on the `cours-releve`
> file: here, it is up to you to write them.

### Success criteria

- `systemctl is-active crond` and `systemctl is-enabled crond` answer `active`
  and `enabled`.
- `cat /etc/cron.d/maintenance-db` shows the variable, and both jobs with
  their markers:

  ```text
  30 3 * * * root find /var/tmp/exports -type f -mtime +7 -delete
  */15 * * * * root /usr/bin/df -h /var
  ```

- A single line runs the purge.
- The second run reports `changed: 0`.

### 🧩 Stuck?

```bash
dsoxlab hint modules-services-cron
```

Hints are progressive and **cost points**: the first one points the way, the
last one unblocks you.

### 🧪 Automated validation

```bash
dsoxlab check modules-services-cron
```

### 🧹 Reset

```bash
dsoxlab clean modules-services-cron
```

The cleanup removes `/etc/cron.d/maintenance-db` and `/var/tmp/exports`, then
gives `crond` back, started and enabled.

### 💡 Going further

`-type f` limits the purge to regular files. Without it, `find … -delete` run
as `root` also removes empty folders, links and sockets older than seven days.
