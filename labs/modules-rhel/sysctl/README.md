# Lab 46: the `sysctl` module (kernel parameters)

> **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If it fails, run `mise install && dsoxlab provision` at the repo root (see
> [root README](../../../README.md#installation) for the details).

## Recap

[**Ansible sysctl module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-sysctl/) (in French)

A kernel parameter (`vm.dirty_ratio`, `net.core.somaxconn`…) lives in two
places: its **active value**, which the kernel uses right now and `sysctl -n`
reads, and a **line in a file** under `/etc/sysctl.d/`, read again at every
boot. `ansible.posix.sysctl` handles both:

- it writes the `name=value` line into the file given by `sysctl_file:`
  (`/etc/sysctl.conf` if you say nothing);
- with `reload: true`, **which is the default**, it reloads that file with
  `sysctl -p <file>` when something changed, which makes the value active at
  once.

The module comes from the `ansible.posix` collection, installed from the repo
root with `ansible-galaxy collection install -r requirements.yml --no-deps`.

## Objectives

By the end of this lab, you will be able to:

1. Set a parameter that is active now **and** at the next boot.
2. Keep your parameters in a dedicated file under `/etc/sysctl.d/`.
3. Predict what `reload: false` does, and what it does not do.
4. Drive several parameters from a single task.
5. Track down a typo in a parameter name.
6. Know what `state: absent` removes, and what it leaves behind.

## Setup

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
ansible db1.lab -m ansible.builtin.ping
```

All exercises write to `/etc/sysctl.d/50-cours.conf`, a file used only by this
course. The challenge uses another file and other parameters. Write your
playbooks in `labs/modules-rhel/sysctl/lab.yml`.

One command is enough to read an active value:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -n vm.dirty_ratio"
```

## Exercise 1: set a parameter in a dedicated file

`vm.dirty_ratio` sets how much memory the kernel lets fill up with data waiting
to be written to disk before it forces the write. First read its active value
on db1.lab with the command above.

Then run this playbook twice:

```yaml
---
- name: Kernel parameters for the course
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Lower vm.dirty_ratio
      ansible.posix.sysctl:
        name: vm.dirty_ratio
        value: "15"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

```bash
ansible-playbook labs/modules-rhel/sysctl/lab.yml
```

Check both places:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -n vm.dirty_ratio"
ansible db1.lab -b -m ansible.builtin.command -a "cat /etc/sysctl.d/50-cours.conf"
```

The task says nothing about `reload:`, yet the active value is 15: `reload`
defaults to `true`. The first run reports `changed`, the second `ok`. The
`value:` option expects a string: the quotes stop YAML from reading a number.

## Exercise 2: predict the effect of `reload: false`

Add this task to the playbook. `kernel.dmesg_restrict: 1` limits reading kernel
messages (`dmesg`) to root.

```yaml
    - name: Restrict dmesg, without reloading
      ansible.posix.sysctl:
        name: kernel.dmesg_restrict
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
        reload: false
```

Before running the playbook, write down what `sysctl -n kernel.dmesg_restrict`
and the file content will show. Run it, then check with the two commands from
exercise 1.

<details><summary>Answer</summary>

The file contains `kernel.dmesg_restrict=1`, but the active value stays `0`.
With `reload: false`, the module writes the file and leaves the kernel alone:
the restriction only applies at the next boot.

</details>

Now remove the `reload: false` line and run again. The task reports `changed`
although the file was already right: the module also compares the active
value, and reloads the file when it differs. So the trap is not forgetting
`reload: true`, it is writing `reload: false`.

## Exercise 3: several parameters, one task

Complete this task to set two network parameters in the same file:
`net.core.somaxconn` to `8192` (queue of connections waiting to be accepted)
and `net.ipv4.tcp_fin_timeout` to `30` (seconds a closed connection spends in
the FIN-WAIT-2 state).

```yaml
    - name: Network settings for the course
      ansible.posix.sysctl:
        name: ???
        value: ???
        sysctl_file: /etc/sysctl.d/50-cours.conf
      loop:
        - ???
        - ???
```

Run the playbook twice. The second run must report `ok` on both loop items.
Check both active values, then the file.

<details><summary>A solution</summary>

```yaml
    - name: Network settings for the course
      ansible.posix.sysctl:
        name: "{{ item.name }}"
        value: "{{ item.value }}"
        sysctl_file: /etc/sysctl.d/50-cours.conf
      loop:
        - { name: net.core.somaxconn, value: "8192" }
        - { name: net.ipv4.tcp_fin_timeout, value: "30" }
```

</details>

## Exercise 4: the typo failure

A colleague added this task, meant to log packets with impossible addresses.
Add it to your playbook and run it.

```yaml
    - name: Log suspicious packets
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martian
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

The task fails. Read the message, then look at the content of
`/etc/sysctl.d/50-cours.conf`. Find the cause, then repair the file.

<details><summary>Answer</summary>

The message ends with
`sysctl: cannot stat /proc/sys/net/ipv4/conf/all/log_martian: No such file or directory`:
the parameter is called `log_martians`, with an `s`. The module has **already
written** the wrong line into the file before reloading it, and the line stays
there: as long as it is present, every reload of this file fails.

To repair, remove the wrong line, then fix the name:

```yaml
    - name: Remove the wrong line
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martian
        state: absent
        sysctl_file: /etc/sysctl.d/50-cours.conf

    - name: Log suspicious packets
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martians
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

</details>

## Exercise 5: what `state: absent` leaves behind

You remove `vm.dirty_ratio` from the file:

```yaml
    - name: Remove vm.dirty_ratio
      ansible.posix.sysctl:
        name: vm.dirty_ratio
        state: absent
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

Before running the playbook, write down the active value you expect afterwards.
Run it, then read `sysctl -n vm.dirty_ratio`.

<details><summary>Answer</summary>

The line is gone from the file, but the active value is still `15`. The module
reloads the file, which no longer mentions this parameter: the kernel keeps the
value it has. It goes back to the distribution's value at the next boot. To
restore it now, you have to write it:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -w vm.dirty_ratio=30"
```

</details>

## Exercise 6: a parameter that carries an interface name

Some parameters contain a network interface name, for example
`net.ipv4.conf.eth0.log_martians`. That name changes from one machine to the
next (`eth0`, `ens18`, `enp1s0`…). The fact
`ansible_facts['default_ipv4']['interface']` gives the name of the interface
that holds the default route.

Write a separate play, with `gather_facts: true`, that sets `log_martians` to
`1` on that interface, in the same file. Check with `sysctl -n`, using the name
you read with
`ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_default_ipv4"`.

<details><summary>A solution</summary>

```yaml
- name: Parameter tied to the main interface
  hosts: db1.lab
  become: true
  gather_facts: true
  tasks:
    - name: Log suspicious packets on the main interface
      ansible.posix.sysctl:
        name: "net.ipv4.conf.{{ ansible_facts['default_ipv4']['interface'] }}.log_martians"
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

On db1.lab, the interface is called `eth0`.

</details>

## Cleanup

Remove the course file, then give the kernel back the distribution's values:
removing the file does not restore them (exercise 5).

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/sysctl.d/50-cours.conf state=absent"
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -w vm.dirty_ratio=30 kernel.dmesg_restrict=0 net.core.somaxconn=4096 net.ipv4.tcp_fin_timeout=60 net.ipv4.conf.all.log_martians=0 net.ipv4.conf.eth0.log_martians=0"
```

`dsoxlab clean modules-rhel-sysctl` does the same.

## Key points

- `ansible.posix.sysctl` writes a line into a file and, by default, makes it
  active at once (`reload: true`).
- One dedicated file under `/etc/sysctl.d/` per purpose rather than
  `/etc/sysctl.conf`.
- `reload: false` leaves the active value unchanged until the next boot.
- A typo in `name:` leaves a wrong line in the file.
- `state: absent` removes the line, not the active value.

## Questions to think about

1. You set ten parameters in the same file. What do you gain by writing
   `reload: false` on the first nine, and what do you risk if the playbook
   stops before the tenth?
2. The same parameter appears in `/etc/sysctl.d/10-app.conf` and in
   `/etc/sysctl.d/90-security.conf`. Which one wins at boot, knowing that the
   files are read in alphabetical order?

## Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## Going further

- `sysctl_set: true` also writes the value into the kernel with `sysctl -w`
  when it differs, even with `reload: false`.
- `ignoreerrors: true` ignores unknown keys on reload.
- The `community.general.modprobe` module loads a kernel module
  (`br_netfilter`, `nf_conntrack`) that some `sysctl` parameters depend on.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-rhel/sysctl/lab.yml
ansible-lint --profile production labs/modules-rhel/sysctl/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file
follows the rules of the chosen profile.
