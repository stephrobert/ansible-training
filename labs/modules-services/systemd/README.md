# Lab: manage services with `systemd_service`

> **Standalone lab.** Prerequisite: the 4 lab VMs answer the Ansible ping
> (`ansible all -m ansible.builtin.ping`). If not, run `dsoxlab provision` at
> the root of the repository.

## Reminder

[**Ansible systemd_service module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-systemd/) (in French)

`ansible.builtin.systemd_service` drives systemd. Each option answers a
different question:

- `state:` sets the state **now**: `started`, `stopped`, `restarted`,
  `reloaded`;
- `enabled:` sets what happens at the **next boot** of the machine;
- `daemon_reload: true` makes systemd reread the unit files;
- `masked: true` forbids any start of the service, even by hand.

`state:` and `enabled:` are independent: one never sets the other.

## Objectives

By the end of this lab, you will know how to:

1. Start a service and make it come back after a reboot.
2. Choose between `reloaded` and `restarted`, and know when `reloaded` fails.
3. Drop your own unit file.
4. Make the new version of a modified unit actually run.
5. Mask a service, then give it back.

## Preparation

`dsoxlab run modules-services-systemd` plays the lab's `setup.yaml` on
**web1.lab**. The course works on Apache (`httpd`) and on a small dashboard
served by Python. The challenge will be about other services.

Write your playbooks in `labs/modules-services/systemd/lab.yml`. Two commands
read the state of a service:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl is-active httpd"
ansible web1.lab -b -m ansible.builtin.command -a "systemctl is-enabled httpd"
```

## Exercise 1: starting is not enough

```yaml
---
- name: Apache on web1
  hosts: web1.lab
  become: true
  tasks:
    - name: httpd package
      ansible.builtin.dnf:
        name: httpd
        state: present

    - name: Start httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: started
```

Run the playbook, then read `is-active` and `is-enabled`. Then reboot web1 and
read both again:

```bash
ansible web1.lab -b -m ansible.builtin.reboot
```

Before the reboot, predict: will Apache be running afterwards?

<details><summary>Answer</summary>

Before the reboot: `active` and `disabled`. After: `inactive` and `disabled`.
`state: started` launched Apache, but nothing launches it again at the next
boot.

</details>

Add `enabled: true` under `state: started`, run twice, then read again.

<details><summary>Answer</summary>

The first run reports `changed`, the second `ok`. Apache is `active` and
`enabled`: it will come back at the next boot.

</details>

## Exercise 2: reload or restart

Some services can reread their configuration without stopping, others cannot.
systemd says so in the `CanReload` property:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p CanReload httpd tuned"
```

Write a play that reloads Apache with `state: reloaded`. Note Apache's PID,
run twice, then read it again:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p MainPID httpd"
```

<details><summary>Answer</summary>

`CanReload=yes` for httpd, `CanReload=no` for tuned. The PID does not change:
Apache reread its configuration without stopping. Both runs report `changed`:
a reload is an action, not a state, so it is not idempotent.

</details>

Now target tuned with the same task, and run. Predict the result first, from
`CanReload`. Then go back to httpd with `state: restarted`, and read the PID
again.

<details><summary>Answer</summary>

On tuned, the task fails:
`Unable to reload service tuned: Failed to reload tuned.service: Job type reload is not applicable for unit tuned.service.`
A service whose `CanReload` is `no` cannot be reloaded. With `restarted`,
Apache has a new PID: it was stopped then started again. `restarted` also
reports `changed` on every run. That is why both states live in handlers, not
in tasks.

</details>

## Exercise 3: your own unit

A unit is dropped like any other file. Here is the content of a `tableau`
unit, which serves the `/srv/tableau` folder over HTTP on port 8095, for the
machine only:

```ini
[Unit]
Description=Tableau de bord interne

[Service]
ExecStart=/usr/bin/python3 -m http.server 8095 --bind 127.0.0.1 --directory /srv/tableau
DynamicUser=yes

[Install]
WantedBy=multi-user.target
```

Write a play with three tasks: create the `/srv/tableau` folder, drop this
file in `/etc/systemd/system/tableau.service` with `copy` and `content:`, then
start and enable `tableau`. Run twice, then read the open ports:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "ss -ltn"
```

<details><summary>Answer</summary>

The first run reports `changed=3`, the second `changed=0`. The dashboard
listens on `127.0.0.1:8095`. A brand new unit is found without
`daemon_reload`: systemd loads it when it is asked for.

</details>

Change the port to `8096` in the unit file, then run. Before reading the ports,
predict: which port does the dashboard listen on? Then read the ports, and what
systemd knows about the file:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p NeedDaemonReload tableau"
```

<details><summary>Answer</summary>

Still 8095. The copy reports `changed`, but nothing restarted the service.
`NeedDaemonReload=yes`: the file changed on disk, and systemd keeps the old
version in memory.

</details>

Add `daemon_reload: true` to the start task. Predict the port again, then run
and read it.

<details><summary>Answer</summary>

The run reports `changed=0`, `NeedDaemonReload` goes to `no`, and the
dashboard **still** listens on 8095. systemd reread the file, but the running
process keeps the old command. `state: started` does nothing on a service that
is already running. It must be restarted.

</details>

## Exercise 4: restart only when the file changes

The restart must happen only if the unit file changed. That is what a handler
is for. Change your play:

- remove `daemon_reload` from the start task;
- the copy task notifies a `Relancer tableau` handler;
- write this handler: it must make systemd reread the file **and** restart
  `tableau`, in a single task.

Set the port to `8097`, then run twice. Read the ports after the first run.

<details><summary>Answer</summary>

The handler:

```yaml
  handlers:
    - name: Relancer tableau
      ansible.builtin.systemd_service:
        name: tableau
        state: restarted
        daemon_reload: true
```

On the first run, the copy reports `changed` and the handler runs
(`changed=2`): the dashboard listens on 8097. On the second run, nothing
changes and the handler does not run: `changed=0`. The module rereads the files
first, then restarts the service.

</details>

## Exercise 5: forbid a service

`enabled: false` removes the automatic start, but does not stop anyone from
starting the service. Masking goes further:

```yaml
---
- name: Forbid Apache
  hosts: web1.lab
  become: true
  tasks:
    - name: Stop and mask httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: stopped
        masked: true
```

Run twice, read `is-enabled`, then try to start Apache by hand:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl start httpd"
```

<details><summary>Answer</summary>

`changed` then `ok`. `is-enabled` answers `masked`, and the manual start is
refused: `Failed to start httpd.service: Unit httpd.service is masked.`

</details>

Give Apache back with `masked: false` and `state: started`, then read
`is-enabled` again. Predict first: will it be `enabled` or `disabled`?

<details><summary>Answer</summary>

`enabled`. Masking did not remove the activation set in exercise 1: once
unmasked, Apache is back to its previous state.

</details>

## Exercise 6: remove a unit

Write a cleanup play with four tasks:

1. stop and disable `tableau`;
2. delete `/etc/systemd/system/tableau.service` with `file` and
   `state: absent`;
3. make systemd reread the units (`daemon_reload: true`, without `name:`);
4. stop and disable `httpd`.

Run it once. Before the second run, predict: what will the first task do on a
unit that no longer exists? Run a second time.

<details><summary>Answer</summary>

The first run succeeds. The second fails on the first task:
`Could not find the requested service tableau: host`. You cannot stop a unit
that systemd no longer knows.

</details>

Make the cleanup replayable. First put the dashboard back with your play from
exercise 4. Then add an `ansible.builtin.service_facts` task at the top of the
cleanup, and run the first task only if `'tableau.service'` is in
`ansible_facts['services']`. Run twice.

<details><summary>Answer</summary>

```yaml
    - name: Read the services
      ansible.builtin.service_facts:

    - name: Stop and disable tableau
      ansible.builtin.systemd_service:
        name: tableau
        state: stopped
        enabled: false
      when: "'tableau.service' in ansible_facts['services']"
```

The first run succeeds. On the second, the task is `skipping` and the play
reports `changed=0`: the cleanup can be replayed without an error.

</details>

## Cleanup

```bash
dsoxlab clean modules-services-systemd
```

The cleanup removes the course and challenge units, unmasks the services,
uninstalls Apache, then gives chronyd and rpcbind back, started and enabled.

## Key takeaways

- `state: started` acts now, `enabled: true` acts at the next boot. You often
  need both.
- `reloaded` needs a service that can reload (`CanReload=yes`). Otherwise the
  task fails.
- `reloaded` and `restarted` report `changed` on every run: they go in
  handlers.
- After a unit file changes, `daemon_reload: true` makes systemd reread it, and
  only a restart runs the new version.
- `masked: true` forbids even a manual start. Unmasking gives back the previous
  state.

## Reflection questions

1. A handler does `state: restarted` without `daemon_reload: true`, after a
   unit file changed. What runs after the restart?
2. You change Apache's configuration with `template:`. Why can the handler use
   `reloaded` for Apache, and not for tuned?

<details><summary>Answers</summary>

1. The old version. systemd restarts the service with what it holds in memory,
   and `NeedDaemonReload` stays `yes`. The same handler needs
   `daemon_reload: true`.
2. Apache declares a reload command (`CanReload=yes`): it rereads its
   configuration without dropping connections. tuned declares none, and the
   task fails. It needs `restarted`.

</details>

## Final challenge

```bash
dsoxlab challenge modules-services-systemd
```

The challenge asks you to write `challenge/solution.yml` from an empty file,
on other services. Once the solution has run, validate:

```bash
dsoxlab check modules-services-systemd
```

## Going further

- A unit without an `[Install]` section is `static`: `enabled: true` reports
  `ok` without enabling anything, and `systemctl enable` only prints a warning.
  Such a unit only starts when another unit asks for it.
- `scope: user` drives a user's services (`systemctl --user`).

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-services/systemd/lab.yml
ansible-lint --profile production labs/modules-services/systemd/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file
follows the rules of the chosen profile.
