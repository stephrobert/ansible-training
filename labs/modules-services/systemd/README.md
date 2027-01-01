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
**web1.lab**. The course works on Apache (`httpd`) and on a small status page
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

Replace the start task with a task that reloads Apache:

```yaml
    - name: Reload httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: reloaded
```

Note Apache's PID, run twice, then read it again:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p MainPID httpd"
```

<details><summary>Answer</summary>

`CanReload=yes` for httpd, `CanReload=no` for tuned. The PID does not change:
Apache reread its configuration without stopping. Both runs report `changed`:
a reload is an action, not a state, so it is not idempotent.

</details>

Now put `name: tuned` in the same task and run. Then put `httpd` back with
`state: restarted`, and read the PID again.

<details><summary>Answer</summary>

On tuned, the task fails:
`Unable to reload service tuned: Failed to reload tuned.service: Job type reload is not applicable for unit tuned.service.`
A service whose `CanReload` is `no` cannot be reloaded. With `restarted`,
Apache gets a new PID: it was stopped then started again. `restarted` also
reports `changed` on every run. That is why both states live in handlers, not
in tasks.

</details>

## Exercise 3: your own unit

A unit is dropped like any other file. This one serves a folder over HTTP on
port 8090, for the machine itself only:

```yaml
---
- name: Status page
  hosts: web1.lab
  become: true
  tasks:
    - name: Served folder
      ansible.builtin.file:
        path: /srv/page-etat
        state: directory
        mode: "0755"

    - name: page-etat unit
      ansible.builtin.copy:
        dest: /etc/systemd/system/page-etat.service
        mode: "0644"
        content: |
          [Unit]
          Description=Internal status page

          [Service]
          ExecStart=/usr/bin/python3 -m http.server 8090 --bind 127.0.0.1 --directory /srv/page-etat
          DynamicUser=yes

          [Install]
          WantedBy=multi-user.target

    - name: Start and enable page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: started
        enabled: true
```

Run twice, then read the open ports:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "ss -ltn"
```

<details><summary>Answer</summary>

The first run reports `changed=3`, the second `changed=0`. The page listens on
`127.0.0.1:8090`. A brand new unit is found without `daemon_reload`: systemd
loads it when it is asked for.

</details>

Change the port to `8091` in the unit file, then run. Read the ports, and what
systemd knows about the file:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "systemctl show -p NeedDaemonReload page-etat"
```

<details><summary>Answer</summary>

The copy reports `changed`, but the page still listens on 8090.
`NeedDaemonReload=yes`: the file changed on disk, and systemd keeps the old
version in memory.

</details>

Add `daemon_reload: true` to the start task, then run again.

<details><summary>Answer</summary>

The run reports `changed=0`, `NeedDaemonReload` goes to `no`, and the page
**still** listens on 8090. systemd reread the file, but the running process
keeps the old command. `state: started` does nothing on a service that is
already started. It has to be restarted.

</details>

## Exercise 4: restart only when the file changes

The restart must only happen if the unit file changed. That is a handler's job.
Add `notify:` to the copy task, remove `daemon_reload` from the start task, and
add the handler at the end of the play:

```yaml
      notify: Restart page-etat

  handlers:
    - name: Restart page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: restarted
        daemon_reload: true
```

Set the port to `8092`, then run twice.

<details><summary>Answer</summary>

On the first run, the copy reports `changed` and the handler runs: the page
listens on 8092. On the second run, nothing changes and the handler does not
run: `changed=0`. The handler does both steps in order: reread the file, then
restart the service.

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

```yaml
---
- name: Clean up
  hosts: web1.lab
  become: true
  tasks:
    - name: Stop and disable page-etat
      ansible.builtin.systemd_service:
        name: page-etat
        state: stopped
        enabled: false

    - name: Remove the unit
      ansible.builtin.file:
        path: /etc/systemd/system/page-etat.service
        state: absent

    - name: Make systemd reread the units
      ansible.builtin.systemd_service:
        daemon_reload: true

    - name: Stop and disable httpd
      ansible.builtin.systemd_service:
        name: httpd
        state: stopped
        enabled: false
```

Run once, then a second time.

<details><summary>Answer</summary>

The first run succeeds. The second fails on the first task:
`Could not find the requested service page-etat: host`. A unit that no longer
exists cannot be stopped. This playbook runs once; to make it replayable, it
would have to check first that the unit exists.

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

The challenge asks you to write `challenge/solution.yml` from an empty file, on
other services. Validation:

```bash
pytest -v labs/modules-services/systemd/challenge/tests/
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
