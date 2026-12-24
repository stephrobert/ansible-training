# First playbook

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. The only prerequisite:
> the lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the root of the
> repository (see the [root README](../../../README.md#installation)).

## 🧠 Reminder

🔗 [**First Ansible playbook: install nginx, open port 80, start the service**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/premier-playbook/)

A playbook is a YAML file that describes the desired state of one or more
machines. It holds one or more **plays**: each names the target machines
(`hosts:`) and the list of **tasks** to run in order. Each task calls a
**module**, which does one thing: install a package, start a service, open a
port.

```yaml
---
- name: <play name>              # free text, shown while it runs
  hosts: <target machines>       # a name, an inventory group, all
  become: true                   # become root through sudo
  gather_facts: false            # skip fact gathering (faster)
  tasks:
    - name: <what the task does>
      ansible.builtin.<module>:
        <parameter>: <value>
```

| Need | Module |
| --- | --- |
| Install or remove a package | `ansible.builtin.dnf` |
| Start a service, enable it at boot | `ansible.builtin.systemd` |
| Open a service in firewalld | `ansible.posix.firewalld` |
| Write a file with a given content | `ansible.builtin.copy` |
| Delete a file | `ansible.builtin.file` |
| Run a command | `ansible.builtin.command` |
| Keep a result, display it | `register:` and `ansible.builtin.debug` |

## 🎯 Objectives

By the end of this lab, you will be able to:

1. Write a playbook and read its `PLAY RECAP`.
2. Start and enable a service, and spot a task that is not idempotent.
3. Open a firewalld service now and after a reboot, and check it from another
   machine.
4. Write a file with an exact content.
5. Keep a task's output with `register:` and display it.
6. Write on your own a playbook that undoes what you set up.

## 🔧 Setup

The exercises run on **web2.lab**. The challenge targets db1.lab: leave it
alone during the course.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/premier-playbook
mkdir essai
cd essai
```

In this directory, `ansible` and `ansible-playbook` use the repository
configuration: the inventory knows the four machines. That configuration adds
a date line under each `TASK` and a timing summary at the end of the playbook.
The outputs below are shortened: no date lines, no summary, no blank lines.

## 📚 Exercise 1: a playbook, a package

Create `cours.yml` in `essai/`:

```yaml
---
- name: Course exercises
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Install vsftpd
      ansible.builtin.dnf:
        name: vsftpd
        state: present
```

Run it:

```bash
ansible-playbook cours.yml
```

```text
PLAY [Course exercises] ********************************************************
TASK [Install vsftpd] **********************************************************
changed: [web2.lab]
PLAY RECAP *********************************************************************
web2.lab                   : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The `PLAY RECAP` counts the tasks of each machine:

| Column | What it counts |
| --- | --- |
| `ok` | tasks that succeeded, whether they changed something or not |
| `changed` | tasks that modified the machine |
| `failed` | tasks that failed; the play stops for that machine |
| `unreachable` | the machine did not answer over SSH |
| `skipped` | tasks skipped by a condition |

**Before running the same command again**, predict the `web2.lab` line.

<details><summary>Answer</summary>

```text
web2.lab                   : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The package is already there: `dnf` notices it and does nothing. A playbook
you can run again without changing anything is **idempotent**.

</details>

## 📚 Exercise 2: start and enable a service

Add this task at the end of `cours.yml`, leaving a blank line before it:

```yaml
    - name: Start and enable vsftpd
      ansible.builtin.systemd:
        name: vsftpd
        state: started
        enabled: true
```

`state: started` starts the service now. `enabled: true` starts it every time
the machine boots. One does not imply the other. Run the playbook, then check:

```bash
ansible-playbook cours.yml
ansible web2.lab -m ansible.builtin.command -a "systemctl is-active vsftpd"
```

```text
web2.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab | CHANGED | rc=0 >>
active
```

Now make a deliberate mistake: replace `name: vsftpd` with `name: vsftp` in
that task, and run again. **Before reading the output**, predict which task
fails, and what happens to the `ok` column.

<details><summary>Answer</summary>

```text
TASK [Start and enable vsftpd] *************************************************
[ERROR]: Task failed: Module failed: Could not find the requested service vsftp: host
Origin: /home/.../essai/cours.yml:12:7
...
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "Could not find the requested service vsftp: host"}
PLAY RECAP *********************************************************************
web2.lab                   : ok=1    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

The `Origin:` line gives the file, line and column of the faulty task. The
install succeeded (`ok=1`), the start failed (`failed=1`).

</details>

Fix the name, then replace `state: started` with `state: restarted`. Run the
playbook **twice** and compare the two `PLAY RECAP` lines.

<details><summary>Answer</summary>

Both runs show `changed=1`:

```text
web2.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`restarted` is an action: the service restarts on every run, so the task always
changes something. `started` is a state: once reached, there is nothing left to
do.

</details>

Put `state: started` back before going on: the next run shows `changed=0`.

## 📚 Exercise 3: open a service in firewalld

Add this task at the end of `cours.yml`, then run the playbook:

```yaml
    - name: Open the ftp service
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        state: enabled
```

The task shows `changed`. Test port 21 on web2 **from another machine**,
control-node.lab. The `wait_for` module waits until a port answers:

```bash
ansible control-node.lab -m ansible.builtin.wait_for -a "host=web2.lab port=21 timeout=5"
```

```text
control-node.lab | FAILED! => {
    "changed": false,
    "elapsed": 5,
    "msg": "Timeout when waiting for web2.lab:21"
}
```

The output is shortened: the `[ERROR]` line and the task reminder were
removed. Compare firewalld's running configuration with its saved
configuration:

```bash
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --query-service=ftp"
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --permanent --query-service=ftp"
```

The first returns `no` (and the command exits with an error), the second
`yes`. Fix the task so the service is open **right away**, without waiting for
a reboot, then run the playbook and the test again.

<details><summary>Answer</summary>

Add `immediate: true`:

```yaml
    - name: Open the ftp service
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        immediate: true
        state: enabled
```

The task shows `changed`: the rule was saved, it is now active. The test
answers:

```text
control-node.lab | SUCCESS => {
    "changed": false,
    "elapsed": 0,
    ...
    "port": 21,
    "search_regex": null,
    "state": "started"
}
```

`permanent: true` writes the rule for the next boots. `immediate: true` applies
it now. You need both.

</details>

## 📚 Exercise 4: write a file with an exact content

Add a task that writes the file `/tmp/premier-playbook.txt` on web2, with mode
`0644` and this exact content, followed by a newline:

```text
This file comes from my first playbook.
```

The module is `ansible.builtin.copy`. Its `dest`, `content` and `mode`
parameters are enough. Run the playbook, then read the file:

```bash
ansible web2.lab -m ansible.builtin.command -a "cat /tmp/premier-playbook.txt"
```

<details><summary>Answer</summary>

```yaml
    - name: Write a note
      ansible.builtin.copy:
        dest: /tmp/premier-playbook.txt
        content: "This file comes from my first playbook.\n"
        mode: "0644"
```

The `\n` inside double quotes is the newline. The mode is quoted: without
quotes, YAML would read a number.

</details>

Add a line to the file by hand:

```bash
ansible web2.lab -b -m ansible.builtin.lineinfile -a "path=/tmp/premier-playbook.txt line=added"
```

**Predict** what your task does on the next run, then check with `--diff`,
which shows what a task modifies:

```bash
ansible-playbook cours.yml --diff
```

<details><summary>Answer</summary>

```text
TASK [Write a note] ************************************************************
--- before: /tmp/premier-playbook.txt
+++ after: /tmp/premier-playbook.txt
@@ -1,2 +1 @@
 This file comes from my first playbook.
-added
changed: [web2.lab]
```

`copy` enforces the whole content of the file: the added line is gone. On the
next run, the task returns `ok`.

</details>

## 📚 Exercise 5: keep a result and display it

Add two tasks:

1. an `ansible.builtin.command` task that runs `systemctl is-active vsftpd`
   and keeps its result in the `vsftpd_state` variable;
2. an `ansible.builtin.debug` task that displays `vsftpd is active`, taking
   the word `active` from `vsftpd_state.stdout`.

<details><summary>Answer</summary>

```yaml
    - name: Read the state of vsftpd
      ansible.builtin.command: systemctl is-active vsftpd
      register: vsftpd_state

    - name: Display the state
      ansible.builtin.debug:
        msg: "vsftpd is {{ vsftpd_state.stdout }}"
```

```text
TASK [Read the state of vsftpd] ************************************************
changed: [web2.lab]
TASK [Display the state] *******************************************************
ok: [web2.lab] => {
    "msg": "vsftpd is active"
}
PLAY RECAP *********************************************************************
web2.lab                   : ok=6    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

</details>

Run the playbook again. All configuration tasks return `ok`, yet the
`PLAY RECAP` still shows `changed=1`. **Which task**, and why?

<details><summary>Answer</summary>

The `command` task. Ansible does not know what a command does: it counts it as
a change on every run, even when it only reads. Your playbook is not at fault.
The `changed_when` option, covered later in the course, tells Ansible.

</details>

## 📚 Exercise 6: undo what you set up

Write `nettoyage.yml`, a playbook that puts web2 back in its starting state:

- vsftpd is no longer installed;
- the `ftp` service is closed in firewalld, now and after a reboot;
- `/tmp/premier-playbook.txt` no longer exists.

The values `state` takes in each module are listed by `ansible-doc`, for
example `ansible-doc ansible.posix.firewalld`.

Run it **twice**. The second run must show `changed=0`, with no error. Then
check:

```bash
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --list-services"
```

The expected answer is `cockpit dhcpv6-client ssh`: `ftp` is gone. If you followed the site lesson before this lab, `http` is there too: the lesson opens it on web1 and web2, and this cleanup only removes what you set up here.

<details><summary>Answer</summary>

```yaml
---
- name: Put web2 back in its starting state
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Remove vsftpd
      ansible.builtin.dnf:
        name: vsftpd
        state: absent

    - name: Close the ftp service
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        immediate: true
        state: disabled

    - name: Remove the note
      ansible.builtin.file:
        path: /tmp/premier-playbook.txt
        state: absent
```

The first run shows `changed=3`, the second `changed=0`.

If you started with a `systemd` task that stops vsftpd, the first run
succeeds, but the second fails:

```text
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "Could not find the requested service vsftpd: host"}
```

On the second run the package is gone, so is the service. Removing the package
is enough: uninstalling it stops and disables vsftpd.

</details>

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to serve
a page on **db1.lab** and make it reachable from another machine. It only gives
the expected state: choosing the tasks is up to you.

## 💡 Going further

- `ansible-playbook cours.yml --check` simulates a run without changing
  anything.
- Handlers restart a service only when its configuration changes.
- Variables avoid repeating `vsftpd` in every task.

## 🔍 Lint with `ansible-lint`

Before running the check, have `ansible-lint` review your solution:

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/premiers-pas/premier-playbook/challenge/solution.yml
```

On a clean solution, the last line is:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

The repository configuration requires the `production` profile, the strictest:
full module names, every task named, file modes quoted.

## 🧹 Cleanup

`dsoxlab clean premiers-pas-premier-playbook` removes what the course and the
challenge set up: vsftpd and `ftp` on web2, httpd and `http` on db1, and the
`essai/` directory.
