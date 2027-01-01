# Fix the clock drift and ship the new version of a unit

## The situation

Correlating the fleet's logs turned into a guessing game last week:
**web1.lab** drifts by several seconds, so its timestamps no longer line up
with the other servers during an incident. Time synchronisation must run and
**come back on its own after a reboot**.

On the same machine, the ops team shipped a new version of its boot marker,
`lab-marker`. Last time the file was copied by hand, and the old version kept
running. Finally, the security audit asks that `rpcbind`, useless on this web
server, can no longer be started at all.

Your mission, from **control-node.lab**:

1. Install the time synchronisation service on **web1.lab**, started now and at
   the next boot.
2. Replace `lab-marker` with its version 2, and make sure **that version is the
   one running**, without restarting it on every run.
3. Forbid `rpcbind`, even for an operator who would type `systemctl start`.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-systemd/ (in French)

## Challenge: three services, three moves

### Task

On **web1.lab**, at the start: the `chrony` package is missing, `lab-marker`
runs in version 1, and `rpcbind` is started and enabled. Write
`challenge/solution.yml`, which brings the machine to this state:

1. The **`chrony`** package is installed, and **`chronyd`** is started and
   enabled at boot.
2. `/etc/systemd/system/lab-marker.service` holds version 2:

   ```ini
   [Unit]
   Description=Lab Marker Service
   After=network.target

   [Service]
   Type=oneshot
   ExecStart=/bin/touch /run/lab-marker.flag
   RemainAfterExit=yes

   [Install]
   WantedBy=multi-user.target
   ```

3. Version 2 is the one that ran: `/run/lab-marker.flag` exists, and
   `lab-marker` is active and enabled at boot.
4. **`rpcbind`** is stopped, and masked.
5. After a reboot of web1, chronyd runs, the version 2 flag is there again, and
   rpcbind does not run.
6. A second run of the playbook reports `changed: 0`.

> 🎯 **No skeleton here, on purpose.** You start from an empty file. The course
> made the same moves on Apache and on a status page: here, it is up to you to
> write them.

`lab-marker` is a `oneshot` unit with `RemainAfterExit=yes`: it runs its command
once, then stays marked `active`.

### Success criteria

- `systemctl is-active chronyd` and `systemctl is-enabled chronyd` answer
  `active` and `enabled`.
- `systemctl show lab-marker -p Description -p NeedDaemonReload` answers
  `Lab Marker Service` and `no`, and `/run/lab-marker.flag` exists.
- `systemctl is-enabled rpcbind` answers `masked`.
- After a reboot, all three points still hold.
- The second run reports `changed: 0`.

### 🧩 Stuck?

```bash
dsoxlab hint modules-services-systemd
```

Hints are progressive and **cost points**: the first one points the way, the
last one unblocks you.

### 🧪 Automated validation

> ⏱️ **One test reboots web1** (about 90 s). It is marked `slow`. Reading
> `is-enabled` does not prove a service comes back at boot: only the reboot
> proves it. While you are trying things out, you can leave it aside:
>
> ```bash
> pytest -m 'not slow' labs/modules-services/systemd/challenge/tests/
> ```
>
> Run the full suite at least once before you consider the challenge done.

```bash
pytest -v labs/modules-services/systemd/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-services-systemd
```

The cleanup removes `lab-marker`, unmasks rpcbind, then gives chronyd and
rpcbind back, started and enabled.

### 💡 Going further

Masking `rpcbind.service` leaves `rpcbind.socket` active until the next boot:
systemd keeps port 111 open. To close the port right away, also stop and mask
`rpcbind.socket`.
