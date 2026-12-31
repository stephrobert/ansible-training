# Lab: the `firewalld` module (manage the RHEL firewall)

> **Standalone lab.** Prerequisites: the lab VMs answer the Ansible ping, and
> the `ansible.posix` collection is installed
> (`ansible-galaxy collection install -r requirements.yml --no-deps` from the
> root of the repository).
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```

## Reminder

[**Ansible firewalld module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-firewalld/)

`ansible.posix.firewalld` drives firewalld, the default firewall of AlmaLinux,
Rocky Linux and RHEL. It allows a predefined service (`service:`), opens a
port (`port:`), creates a zone or puts a rule in a zone (`zone:`).

firewalld keeps two configurations. The **runtime** is what filters right
now; it is lost on reload and on reboot. The **permanent** configuration is
written in `/etc/firewalld/`; it is read again on reload and at boot. The
`permanent:` and `immediate:` options say which of the two the task changes.

## Objectives

By the end of this lab, you will be able to:

1. Read the firewall state of a machine.
2. Allow a predefined service and check its effect from the network.
3. Predict what `permanent:` and `immediate:` do, alone or together.
4. Reload firewalld from Ansible, and know when it is needed.
5. Create a zone and put a rule in it.
6. Remove a rule, and know what the module can do when firewalld is stopped.

## Setup

The course works on **web2.lab**; the challenge is about web1.lab.
`dsoxlab run modules-rhel-firewalld` puts the firewall of both machines back
in its starting state. Write your playbooks in
`labs/modules-rhel/firewalld/lab.yml`, and run them from the root of the
repository:

```bash
ansible-playbook labs/modules-rhel/firewalld/lab.yml
```

## Exercise 1: read the firewall state

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --list-all"
```

The output starts with `public (active)`: `public` is the default zone, and it
applies to the `eth0` interface. The `services:` line gives what is allowed:
`cockpit dhcpv6-client ssh`. Everything else is refused.

`firewall-cmd --list-all` reads the runtime. Add `--permanent` to read the
permanent configuration. Both are identical for now.

## Exercise 2: Apache behind the firewall

This playbook installs Apache on web2 and starts it:

```yaml
---
- name: Servir une page sur web2
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Installer Apache
      ansible.builtin.dnf:
        name: httpd
        state: present

    - name: Poser une page
      ansible.builtin.copy:
        dest: /var/www/html/index.html
        content: "Apache sur web2\n"
        mode: "0644"

    - name: Démarrer Apache
      ansible.builtin.systemd_service:
        name: httpd
        state: started
        enabled: true
```

Run it. Apache is running. Before running the next command from your
workstation, write down what it will display:

```bash
curl -m 5 http://web2.lab/
```

<details><summary>Answer</summary>

```text
curl: (7) Failed to connect to web2.lab port 80 after 0 ms: Could not connect to server
```

Apache is listening, but firewalld refuses the connection: the `http` service
is not allowed in the `public` zone.

</details>

Add a task that allows the predefined `http` service, in the runtime and in
the permanent configuration:

```yaml
    - name: Autoriser HTTP
      ansible.posix.firewalld:
        service: ???
        state: enabled
        permanent: ???
        immediate: ???
```

Run the playbook, then run `curl` again: it displays `Apache sur web2`. Run
the playbook again: the task answers `ok`.

<details><summary>A solution</summary>

```yaml
        service: http
        state: enabled
        permanent: true
        immediate: true
```

</details>

A predefined service groups ports under a name: `http` is `80/tcp`.
`firewall-cmd --get-services` lists them all. A service name reads more easily
than a port number.

## Exercise 3: `permanent` alone, then the reload

Replace the playbook's tasks with this one, which opens port `8008/tcp`:

```yaml
    - name: Ouvrir 8008 en permanent seulement
      ansible.posix.firewalld:
        port: 8008/tcp
        state: enabled
        permanent: true
```

Before running it, write down where the port will show up: in the runtime, in
the permanent configuration, or in both. Run it, then check:

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --list-ports"
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --permanent --list-ports"
```

<details><summary>Answer</summary>

The runtime holds nothing, the permanent configuration holds `8008/tcp`. The
port is therefore not open: it will be after a reload or a reboot.

</details>

Reload firewalld from the playbook. The `systemd_service` module does it with
the `reloaded` state, which reads the permanent configuration again without
cutting current connections:

```yaml
    - name: Recharger firewalld
      ansible.builtin.systemd_service:
        name: firewalld
        state: ???
```

Run both commands again: `8008/tcp` is now in both.

<details><summary>A solution</summary>

```yaml
        state: reloaded
```

The task answers `changed` on every run: a reload always runs. In a real
playbook, it goes in a handler, notified only when a permanent rule changed.

</details>

## Exercise 4: `immediate` alone

Add a task that opens `8009/tcp` with `immediate: true` and without
`permanent:`, then run the playbook.

Before reading both port lists again, write down where `8009/tcp` shows up.

Then move the reload task of exercise 3 after this task, run the playbook
again, and read both lists again. Write down where `8009/tcp` is before you
read them.

<details><summary>Answer</summary>

After the task, `8009/tcp` is in the runtime only. The reload reads the
permanent configuration and replaces the runtime: `8009/tcp` disappears. A
reboot would do the same. A task with neither `permanent:` nor `immediate:`
behaves like this one: the module answers
`Non-permanent operation, Changed port ... to enabled`.

This is the trap that loses rules at reboot: everything works until the next
maintenance. For a rule that must last, write `permanent: true` and
`immediate: true`.

</details>

## Exercise 5: create a zone

A zone groups rules that apply to interfaces or source addresses. The module
creates a zone with `zone:` and `state: present`:

```yaml
    - name: Créer la zone atelier
      ansible.posix.firewalld:
        zone: atelier
        state: present
        permanent: true
```

Add after it a task that allows `http` in this zone, with `zone: atelier`,
`permanent: true` and `immediate: true`. Before running the playbook, write
down what this second task will answer.

<details><summary>Answer</summary>

It fails:

```text
ERROR: Exception caught: org.fedoraproject.FirewallD1.Exception: INVALID_ZONE: atelier
```

The zone only exists in the permanent configuration. `immediate: true` asks to
change the runtime, where it does not exist yet. A zone is only created in
permanent: with `immediate: true` on the creation task, the module refuses
with `Zone operations must be permanent`.

</details>

Put the reload task between the zone creation and the rule, then run again.
Check:

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --zone=atelier --list-all"
```

The `services:` line displays `http`. The zone has neither interface nor
source yet: it filters no traffic. The module's `source:` option gives it one,
for example `source: 192.0.2.0/24`.

Choose the source with care: an address bound to a zone that does not allow
`ssh` can no longer open a new SSH connection to the machine. Sessions already
open keep working, which hides the cut until the next connection. Never bind
the control node's address, or the lab network (`10.10.20.0/24`), to such a
zone.

Do not change the default zone of a remote machine without a way back: the
default zone applies to interfaces that belong to no zone, and Ansible's SSH
connection depends on it.

## Exercise 6: remove a rule

The module has no `absent` state for a rule: you remove it with
`state: disabled`. Write a task that closes `8008/tcp` in the runtime and in
the permanent configuration, run it, then check both port lists.

<details><summary>A solution</summary>

```yaml
    - name: Fermer 8008
      ansible.posix.firewalld:
        port: 8008/tcp
        state: disabled
        permanent: true
        immediate: true
```

</details>

## Exercise 7: firewalld stopped

Stop firewalld on web2:

```bash
ansible web2.lab -m ansible.builtin.systemd_service -a "name=firewalld state=stopped"
```

Run a task that opens `7000/tcp` with `permanent: true` and
`immediate: true`. It fails:

```text
firewall is not currently running, unable to perform immediate actions without a running firewall daemon
```

Remove `immediate: true` and run again. Before that, write down what the task
will answer.

<details><summary>Answer</summary>

It answers `changed`, with `(offline operation)` in its message: the module
writes the permanent configuration without firewalld. Start firewalld again:

```bash
ansible web2.lab -m ansible.builtin.systemd_service -a "name=firewalld state=started enabled=true"
```

`firewall-cmd --list-ports` displays `7000/tcp`: at startup, firewalld read
the permanent configuration.

</details>

In a playbook, start and enable firewalld before the first rule, with
`ansible.builtin.systemd_service` and `state: started`, `enabled: true`.

## Cleanup

```bash
dsoxlab clean modules-rhel-firewalld
```

The command removes Apache, the `atelier` zone and the ports opened by the
course on web2, and puts web1 back in its starting state.

## Key points

- `permanent: true` writes the configuration read at boot; `immediate: true`
  changes the runtime. For a rule that must last: both.
- A runtime-only rule disappears on reload and on reboot.
- `systemd_service` with `state: reloaded` reads the permanent configuration
  again.
- A zone is created in permanent only, and only exists in the runtime after a
  reload.
- A rule is removed with `state: disabled`.
- firewalld stopped: `immediate: true` fails, `permanent: true` alone passes.

## Questions

1. A colleague opened a port with `permanent: true` only. The service cannot
   be reached, but the port shows up in `--permanent --list-ports`. What
   happened, and what are the two ways to fix it?
2. Your playbook creates a zone then adds a rule to it. Where do you put the
   reload, and why not in a handler?
3. Why does a test that reads `--permanent` not prove that a rule will survive
   a reboot, while a reboot followed by `--list-ports` does?

## Final challenge

The brief is in [`challenge/README.md`](challenge/README.md).

## Going further

- `rich_rule:` writes detailed rules: source address, rate limit, logging.
- `ansible.posix.firewalld_info` reads the state of zones without changing
  anything. It is for checking, not for creating.
- A custom service is declared in `/etc/firewalld/services/<name>.xml`, then
  allowed with `service:`.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/firewalld/lab.yml
ansible-lint labs/modules-rhel/firewalld/challenge/solution.yml
```
