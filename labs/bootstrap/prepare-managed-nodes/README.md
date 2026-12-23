# Prepare the managed nodes

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **standalone**. Single prerequisite: the lab
> VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the root of the
> repository (see the [root README](../../../README.md#installation)).

## 🧠 Reminder

🔗 [**Prepare Ansible managed nodes**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/preparer-noeuds-geres/) (in French)

A new machine leaves provisioning with an account, an SSH key and a few
packages. Before running the training playbooks on it, it needs a known
baseline: a synchronised clock, a running firewall that lets SSH through,
names that resolve. This work is done with Ansible itself, in a playbook that
can be replayed without breaking anything.

| Need | Module |
| --- | --- |
| Install a package | `ansible.builtin.dnf` |
| Start a service, enable it at boot | `ansible.builtin.systemd` |
| Ensure a line in a file | `ansible.builtin.lineinfile` |
| Open a service in firewalld | `ansible.posix.firewalld` |
| Set the SELinux mode | `ansible.posix.selinux` |

The full bootstrap of the repository, the one `mise run provision` runs, is
`bootstrap/prepare-managed-nodes.yml` at the root of the repository.

## 🎯 Objectives

By the end of this lab, you will be able to:

1. Install a package and start its service, and read a second run at
   `changed=0`.
2. Tell a started service from a service enabled at boot.
3. Make `lineinfile` replace a line instead of duplicating it.
4. Open a firewalld service now and after a reboot.
5. Check that SELinux is in enforcing mode, without changing anything.

## 🔧 Setup

`dsoxlab run bootstrap-prepare-managed-nodes` has set the starting state of the
challenge: chronyd and firewalld are stopped on web1, web2 and db1. The
exercises are done on **control-node.lab**, which is not graded.

```bash
cd $ANSIBLE_TRAINING/labs/bootstrap/prepare-managed-nodes
mkdir essai
cd essai
```

In this folder, `ansible` and `ansible-playbook` use the repository
configuration: the inventory knows the four machines. This configuration adds
a date line under each `TASK` and a summary of task durations at the end of a
playbook. The outputs below are shortened: no date lines, no summary, no blank
lines.

## 📚 Exercise 1: install a package and start its service

Create `essai.yml` in `essai/`:

```yaml
---
- name: Exercices du cours
  hosts: control-node.lab
  become: true
  gather_facts: false
  tasks:
    - name: Installer at
      ansible.builtin.dnf:
        name: at
        state: present

    - name: Démarrer atd
      ansible.builtin.systemd:
        name: atd
        state: started
```

Run it:

```bash
ansible-playbook essai.yml
```

```text
PLAY [Exercices du cours] ******************************************************
TASK [Installer at] ************************************************************
changed: [control-node.lab]
TASK [Démarrer atd] ************************************************************
changed: [control-node.lab]
PLAY RECAP *********************************************************************
control-node.lab           : ok=2    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**Before running the same command again**, predict the `PLAY RECAP`.

<details><summary>Answer</summary>

```text
control-node.lab           : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The package is installed and the service is running: both modules find the
requested state already there, and do nothing. This is what an idempotent
playbook means.

</details>

## 📚 Exercise 2: started is not enabled

Check whether atd will start again with the machine:

```bash
ansible control-node.lab -m ansible.builtin.command -a "systemctl is-enabled atd"
```

```text
control-node.lab | CHANGED | rc=0 >>
enabled
```

Your playbook did not ask for it: the package enables atd when it is
installed. Disable it, then run the playbook again:

```bash
ansible control-node.lab -b -m ansible.builtin.systemd -a "name=atd enabled=false"
ansible-playbook essai.yml
ansible control-node.lab -m ansible.builtin.command -a "systemctl is-enabled atd"
```

**Predict** the result of the last command.

<details><summary>Answer</summary>

Shortened output:

```text
control-node.lab | FAILED | rc=1 >>
disabledThe command exited with a non-zero return code.
```

The playbook answered `ok` on both tasks: atd is still running, and
`state: started` only looks at the current state. At the next reboot, atd will
not come back. `systemctl is-enabled` exits with 1 for a disabled service, and
Ansible counts that code as a failure.

</details>

Add to the `Démarrer atd` task the option that enables it at boot. Run the
playbook again, then the `systemctl is-enabled atd` command.

<details><summary>Answer</summary>

```yaml
    - name: Démarrer atd
      ansible.builtin.systemd:
        name: atd
        state: started
        enabled: true
```

```text
TASK [Démarrer atd] ************************************************************
changed: [control-node.lab]
```

```text
control-node.lab | CHANGED | rc=0 >>
enabled
```

</details>

## 📚 Exercise 3: replace a line instead of adding one

Add this task at the end of `essai.yml`. It writes to a test file,
`/tmp/essai-hosts`, not to `/etc/hosts`:

```yaml
    - name: Inscrire essai.lab
      ansible.builtin.lineinfile:
        path: /tmp/essai-hosts
        create: true
        mode: "0644"
        regexp: '^\S+\s+essai\.lab\b'
        line: "{{ essai_ip }} essai.lab essai"
```

`regexp` points at the line to replace: any line that starts with an address
followed by `essai.lab`. **Predict** what `ansible-playbook essai.yml` gives,
with nothing else on the command line.

<details><summary>Answer</summary>

Shortened output:

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.lineinfile' failed: Error while resolving value for 'line': 'essai_ip' is undefined
```

The `essai_ip` variable is defined nowhere. Ansible stops on this task, the
first two have already run.

</details>

Give the variable a value with `-e`, then change it:

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.99
ansible-playbook essai.yml -e essai_ip=10.10.20.98
ansible control-node.lab -m ansible.builtin.command -a "cat /tmp/essai-hosts"
```

Both runs show `changed` on `Inscrire essai.lab`. **Predict** the content of
the file.

<details><summary>Answer</summary>

```text
control-node.lab | CHANGED | rc=0 >>
10.10.20.98 essai.lab essai
```

A single line: on the second run, `lineinfile` found the `essai.lab` line
through the `regexp`, and replaced it.

</details>

Remove the `regexp:` line from the task, then run again with a third address,
`10.10.20.97`, and read the file again. Predict before running.

<details><summary>Answer</summary>

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.97
ansible control-node.lab -m ansible.builtin.command -a "cat /tmp/essai-hosts"
```

```text
control-node.lab | CHANGED | rc=0 >>
10.10.20.98 essai.lab essai
10.10.20.97 essai.lab essai
```

Without `regexp`, `lineinfile` only checks that the exact line exists. It does
not, so it adds it, and the old one stays. Two addresses for one name: this is
the duplicate the challenge refuses in `/etc/hosts`.

</details>

## 📚 Exercise 4: firewalld, now and after a reboot

On web2, firewalld was stopped by the lab setup. Run this command, which tries
to open the `ftp` service there:

```bash
ansible web2.lab -b -m ansible.posix.firewalld -a "service=ftp permanent=true immediate=true state=enabled"
```

**Predict** the result.

<details><summary>Answer</summary>

Shortened output:

```text
web2.lab | FAILED! => {
    "changed": false,
    "msg": "firewall is not currently running, unable to perform immediate actions without a running firewall daemon"
}
```

`immediate: true` acts on the running firewall. If it is stopped, the module
refuses. Nothing changed on web2.

</details>

On control-node.lab, firewalld is running. Add to `essai.yml` a task that
opens `ftp` with `permanent: true` only, without `immediate`. Run it, then
query both firewalld configurations:

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.97
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --query-service=ftp"
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --permanent --query-service=ftp"
```

<details><summary>Answer</summary>

```yaml
    - name: Autoriser ftp
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        state: enabled
```

Shortened outputs, in order:

```text
control-node.lab | FAILED | rc=1 >>
noThe command exited with a non-zero return code.
```

```text
control-node.lab | CHANGED | rc=0 >>
yes
```

`permanent: true` alone writes the rule to the permanent configuration. The
running firewall does not know it yet: it will read it at the next reload or
reboot.

</details>

Add `immediate: true` to the task, run the playbook again
(`ansible-playbook essai.yml -e essai_ip=10.10.20.97`), then the first of the
two `firewall-cmd` commands. Predict what it prints.

<details><summary>Answer</summary>

```text
TASK [Autoriser ftp] ***********************************************************
changed: [control-node.lab]
```

```text
control-node.lab | CHANGED | rc=0 >>
yes
```

With both options, the rule is active right away and survives a reboot. With
`immediate` alone, it would be lost at the next reload.

</details>

## 📚 Exercise 5: SELinux, check without changing

Look at the SELinux mode of the four machines:

```bash
ansible rhce_lab:control -m ansible.builtin.command -a getenforce
```

```text
control-node.lab | CHANGED | rc=0 >>
Enforcing
web2.lab | CHANGED | rc=0 >>
Enforcing
db1.lab | CHANGED | rc=0 >>
Enforcing
web1.lab | CHANGED | rc=0 >>
Enforcing
```

The order of the machines can change from one run to the next. Add to
`essai.yml` an `ansible.posix.selinux` task that asks for the `enforcing` mode
with the `targeted` policy. **Predict** the result of this task, then run the
playbook again with `ansible-playbook essai.yml -e essai_ip=10.10.20.97`.

<details><summary>Answer</summary>

```yaml
    - name: SELinux en enforcing
      ansible.posix.selinux:
        state: enforcing
        policy: targeted
```

```text
TASK [SELinux en enforcing] ****************************************************
ok: [control-node.lab]
PLAY RECAP *********************************************************************
control-node.lab           : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The image is already in enforcing mode: the task changes nothing. In a
bootstrap, it makes sure the machine stays there, even if someone switched it
to permissive.

</details>

## 📚 Exercise 6: clean up

Remove what the exercises left on control-node.lab, then the test folder:

```bash
ansible control-node.lab -b -m ansible.posix.firewalld -a "service=ftp permanent=true immediate=true state=disabled"
ansible control-node.lab -b -m ansible.builtin.dnf -a "name=at state=absent"
ansible control-node.lab -b -m ansible.builtin.file -a "path=/tmp/essai-hosts state=absent"
cd ..
rm -r essai
cd $ANSIBLE_TRAINING
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --list-services"
```

The last command exits with 0 and no longer shows `ftp`:

```text
control-node.lab | CHANGED | rc=0 >>
cockpit dhcpv6-client ssh
```

## 🤔 Questions

1. A playbook starts a service with `state: started` and no `enabled: true`.
   Everything is green. When will the problem show up, and who will see it?
2. Why anchor the `lineinfile` `regexp` on the name rather than on the
   address, when the address can change?
3. You open SSH with `immediate: true` alone on a remote server. What happens
   at the next `firewall-cmd --reload`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- Read `bootstrap/prepare-managed-nodes.yml` at the root of the repository: it
  also installs the Python packages of the modules, sets the timezone, and
  lists every node in `/etc/hosts` from their facts.
  On these VMs, `/etc/hosts` starts with a cloud-init header
  (`manage_etc_hosts`): cloud-init can rewrite it at boot and drop those
  lines. If `ping web1.lab` no longer resolves the name, run
  `mise run bootstrap-nodes` again.
- The `ansible.builtin.raw` module sends a command over SSH without going
  through Python: it is the one that installs Python on a machine that does
  not have it yet.
