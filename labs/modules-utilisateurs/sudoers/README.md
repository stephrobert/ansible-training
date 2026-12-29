# `sudoers:` module (manage sudo rights)

> 💡 **Landing directly on this lab without having done the previous ones?**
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

## 🧠 Recap

🔗 [**Ansible sudoers module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/utilisateurs/module-sudoers/) (in French)

`community.general.sudoers:` writes one rule per file in `/etc/sudoers.d/`,
and has `visudo -cf` check it before putting it in place. It is the reference
module to manage sudo rights idempotently. It is safer than a `lineinfile:` on
`/etc/sudoers`: a malformed line is not rejected there, it goes straight to
disk.

This module belongs to the **`community.general`** collection: on Ansible Core
2.20, you need `ansible-galaxy collection install -r requirements.yml --no-deps` (from the repository root).

Main options: **`name:`** (name of the file in `/etc/sudoers.d/`), **`user:`** or
**`group:`**, **`commands:`**, **`nopassword:`**, **`state:`**, **`runas:`**,
**`validation:`** (by default `detect`, which calls `visudo -cf` when `visudo`
is present).

> ⚠️ **Important about `nopassword:`**: the default is **`true`** (sudo
> without password), and has been since the module was created. To require a
> password, set `nopassword: false` **explicitly**. Without that line, the rule
> carries `NOPASSWD:`.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Create** a simple sudo rule with the `sudoers:` module.
2. **Limit** access to **specific commands** (least privilege principle).
3. **Require** a password with `nopassword: false`, since the module's default
   is `true` (no password).
4. **Manage** rules **on a group** rather than an individual user.
5. **Why** you should **never** modify `/etc/sudoers` directly.

## 🔧 Preparation

The exercises work on three accounts and one group that belong to this course:
`carole`, `david`, `appli` and `support`. Create them on db1.lab:

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
ansible db1.lab -b -m ansible.builtin.user -a "name=carole"
ansible db1.lab -b -m ansible.builtin.user -a "name=david"
ansible db1.lab -b -m ansible.builtin.user -a "name=appli"
ansible db1.lab -b -m ansible.builtin.group -a "name=support"
```

Every exercise adds its tasks to the same file,
`labs/modules-utilisateurs/sudoers/lab.yml`. Create it with this empty play:

```yaml
---
- name: Sudoers course
  hosts: db1.lab
  become: true
  tasks:
```

After each addition, run the play again:

```bash
ansible-playbook labs/modules-utilisateurs/sudoers/lab.yml
```

## 📚 Exercise 1 — Why not `lineinfile:` on `/etc/sudoers`

```yaml
# ❌ DANGEROUS
- ansible.builtin.lineinfile:
    path: /etc/sudoers
    line: "alice ALL=(ALL) NOPASSWD:ALL"
```

🔍 **Risks**:

- If the line is **malformed** (typo, syntax sudo does not know), nothing
  rejects it: `lineinfile:` writes it as is.
- Since sudo 1.9.3, `sudo` ignores the faulty line and prints the syntax error
  on **every** call, for every user. The other rules still apply. Before 1.9.3,
  `sudo` refused to work as long as the file contained an error.
- If the mistake hits the `root` line or the line of the account that manages
  the machine, that account **loses** `sudo`. You then need another root access
  (console, `su`) to repair it.

**With the `sudoers:` module**, the `visudo -cf` validation runs **by default**:
an invalid file is not put in place. Exercise 8 shows what happens when you
disable it.

## 📚 Exercise 2 — A full rule, with a password

Add to `lab.yml` a `community.general.sudoers` task that gives **carole** every
command, **with** a password. The file is named `cours-carole`.

Run the play, then read the file:

```bash
ansible db1.lab -b -a "cat /etc/sudoers.d/cours-carole"
ansible db1.lab -b -a "stat -c '%U %G %a' /etc/sudoers.d/cours-carole"
```

<details><summary>Answer</summary>

```yaml
    - name: Full sudo for carole, with a password
      community.general.sudoers:
        name: cours-carole
        user: carole
        commands: ALL
        nopassword: false
        state: present
```

The file contains:

```text
carole ALL= ALL
```

It belongs to `root:root`, with mode `440`.

</details>

🔍 **Observation**: without the `nopassword: false` line, the file would
contain `carole ALL=NOPASSWD: ALL`. The module's default is `true`.

The module has:

- **Validated** the syntax with `visudo -cf` before writing the file.
- **Set the right permissions**: `0440` (read-only, for `root` and the `root`
  group). With another mode, `visudo -c` reports `bad permissions, should be
  mode 0440`, but the rule still applies. If everyone can write the file
  (`0666`), sudo rejects it: `is world writable`. Same rejection if the file
  does not belong to root.

## 📚 Exercise 3 — Sudo without a password (`nopassword: true`)

Add a task that gives **david** every command, **without** a password, in the
file `cours-david-nopass`. Run the play, then read the file.

<details><summary>Answer</summary>

```yaml
    - name: Sudo without a password for david
      community.general.sudoers:
        name: cours-david-nopass
        user: david
        commands: ALL
        nopassword: true
        state: present
```

```text
david ALL=NOPASSWD: ALL
```

</details>

**`NOPASSWD:`** = sudo without a password prompt.

**Legitimate cases**:

- **ansible account** on a managed node (`NOPASSWD:ALL` for every module).
- **CI/CD** account that must run commands without interaction.

**Dangerous cases**: **human users**. An attacker who takes over the account
gets `root` immediately. Avoid it unless there is a precise technical reason.

## 📚 Exercise 4 — Limit the commands (least privilege)

carole must be able to **restart** and **start** the `chronyd` service, without
a password, and nothing else. Add the task, in the file `cours-carole-chronyd`.
Commands are written with their absolute path.

Run the play, then ask sudo what carole may run:

```bash
ansible db1.lab -b -a "sudo -l -U carole"
```

<details><summary>Answer</summary>

```yaml
    - name: Allow carole to restart and start chronyd
      community.general.sudoers:
        name: cours-carole-chronyd
        user: carole
        commands:
          - /usr/bin/systemctl restart chronyd
          - /usr/bin/systemctl start chronyd
        nopassword: true
        state: present
```

On top of the exercise 2 rule, the `sudo -l` list contains:

```text
    (root) NOPASSWD: /usr/bin/systemctl restart chronyd, /usr/bin/systemctl start chronyd
```

</details>

🔍 **Observation**: without a password, carole can only run these two
commands. For `sudo -n systemctl restart sshd`, sudo answers `a password is
required`: that command is only covered by the exercise 2 rule, which asks for
the password.

`systemctl status chronyd` has no place in the rule: carole already runs it
without sudo. Adding it widens the rule and gives her nothing.

**Least privilege pattern**: combine with a dedicated user and restricted SSH
keys (`authorized_key:` module): a developer can **only** restart their
service, without full root access.

## 📚 Exercise 5 — Rules on a **group** rather than a user

Every member of the **support** group must get every command, **with** a
password. Add the task, in the file `cours-support`. Run the play, then read
the file.

<details><summary>Answer</summary>

```yaml
    - name: Full sudo for the support group
      community.general.sudoers:
        name: cours-support
        group: support
        commands: ALL
        nopassword: false
        state: present
```

```text
%support ALL= ALL
```

</details>

🔍 **Observation**: the **`%`** prefix marks a group in sudoers syntax. Every
user of the `support` group inherits the rights.

**Advantage**: adding a new member = `usermod -aG support carl` → automatically
a sudoer. No need to modify the sudoers file.

## 📚 Exercise 6 — `runas:` (run as...)

By default, `sudo` runs as `root`. `runas:` lets you **force another user** as
the target.

carole must be able to run the script `/opt/appli/bin/relancer.sh` **as
appli**, without a password. Add the task, in the file
`cours-carole-as-appli`. Run the play, then read `sudo -l -U carole` again.

<details><summary>Answer</summary>

```yaml
    - name: Allow carole to run relancer.sh as appli
      community.general.sudoers:
        name: cours-carole-as-appli
        user: carole
        runas: appli
        commands: /opt/appli/bin/relancer.sh
        nopassword: true
        state: present
```

The file contains:

```text
carole ALL=(appli)NOPASSWD: /opt/appli/bin/relancer.sh
```

</details>

🔍 **Observation**: `(appli)` forces the command to run **as `appli`**, not
root. carole can run `sudo -u appli /opt/appli/bin/relancer.sh` without a
password. With `sudo /opt/appli/bin/relancer.sh`, which targets root, sudo asks
for her password: only the exercise 2 rule covers that case.

**Use case**: an operator can restart an app as the application user
**without root escalation**.

## 📚 Exercise 7 — Deletion (`state: absent`)

Take david's rights away. In `lab.yml`, replace the exercise 3 task with a task
that deletes the file `cours-david-nopass`. Run the play, then check:

```bash
ansible db1.lab -b -a "sudo -l -U david"
```

<details><summary>Answer</summary>

```yaml
    - name: Revoke david's sudo rights
      community.general.sudoers:
        name: cours-david-nopass
        state: absent
```

```text
User david is not allowed to run sudo on db1.
```

</details>

🔍 **Observation**: the **file** `/etc/sudoers.d/cours-david-nopass` is
deleted, and david has no sudo rights anymore. Only `name:` is used to find the
file: `user:` and `commands:` are not needed.

The module **only** touches the file named by `name:`. The other files in
`/etc/sudoers.d/` are not affected.

## 📚 Exercise 8 — The trap: `validation:` disabled

Add this task, which carries a wrong rule and disables the check:

```yaml
    - name: Faulty rule without validation
      community.general.sudoers:
        name: cours-broken
        user: carole
        commands: "INVALID SYNTAX !@#$"
        validation: absent
```

Run the play. The task is `changed`, with no error. Then ask `visudo`. It
answers with exit code 1, so Ansible shows the command as failed
(`FAILED | rc=1`), followed by the `visudo` message:

```bash
ansible db1.lab -b -a "visudo -c"
```

<details><summary>What you should read</summary>

```text
/etc/sudoers.d/cours-broken:1:30: syntax error
carole ALL=NOPASSWD: INVALID SYNTAX !@#$
```

</details>

What `sudo` (1.9.3 and later) does with this file:

- the faulty rule is **ignored**;
- the other rules, those of `/etc/sudoers` and of the other files in
  `/etc/sudoers.d/`, **still apply**;
- the syntax error is printed on **every** `sudo` call, whatever the user;
- `sudo` is not blocked for everyone. But the rule you wanted to set does not
  exist, and nothing tells you so at deployment time.

Now remove the `validation: absent` line, and change the file name to
`cours-broken-2`. Run again: this time, the task fails before writing.

<details><summary>What you should read</summary>

```text
[ERROR]: Task failed: Module failed: Failed to validate sudoers rule:
stdin:1:30: syntax error
carole ALL=NOPASSWD: INVALID SYNTAX !@#$
```

`/etc/sudoers.d/cours-broken-2` does not exist.

</details>

To finish, delete this task from `lab.yml`, then remove the faulty file with
`state: absent`, as in exercise 7.

**Rule**: **do not disable `validation:`**. Validation costs a few
milliseconds, and it makes the task fail instead of writing a rule that will
not apply.

## 🧹 Cleanup

Remove the course files, accounts and group, then your `lab.yml`:

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /etc/sudoers.d/cours-*"
ansible db1.lab -b -m ansible.builtin.user -a "name=carole state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.user -a "name=david state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.user -a "name=appli state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.group -a "name=support state=absent"
rm labs/modules-utilisateurs/sudoers/lab.yml
```

Check that the sudo configuration is sound:

```bash
ansible db1.lab -b -a "visudo -c"
```

## 🔍 Observations to note

- **`community.general.sudoers:` module** (not builtin, collection required).
- **Automatic validation** via `visudo -cf`, **always leave it enabled**.
- **Sets the correct permissions** automatically (`0440`).
- **`commands:`** for least privilege (specific commands only).
- **`group:`** for rules on a group (`%` prefix in sudoers syntax).
- **`runas:`** to run as another user (not root by default).
- **`nopassword: true`** = sudo without a password, and it is the default.
  Reserve it for technical / CI accounts; write `nopassword: false` for humans.
- **Never** modify `/etc/sudoers` directly, always `/etc/sudoers.d/*`.

## 🤔 Reflection questions

1. You want to give developers the right to **restart their app** without giving
   them full sudo. Combine `commands:`, `runas:`, and `nopassword:` for the
   complete scenario.

2. Why is `/etc/sudoers.d/<file>` **safer** than `/etc/sudoers` directly? (hint:
   rule isolation, granularity, rollback).

3. A colleague enables `validation: absent` "because it crashes in CI without
   root access". How do you **actually** solve their problem (without disabling
   the validation)?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **Defaults pattern**: `Defaults env_keep += "ANSIBLE_*"` to preserve some
  Ansible env variables. To be managed via `template:` on `/etc/sudoers.d/defaults`.
- **`community.general.sudoers: noexec: true`**: prevents the programs run via
  sudo from launching their own sub-shells.
- **Sudo audit**: `journalctl -u sudo` or `/var/log/secure` (RHEL) trace all the
  sudo invocations. Combine with `Defaults log_input,log_output` for a full audit.
- **`!command`** in `commands:`: **forbid** a command even inside an `ALL`.
  E.g. `commands: ['ALL', '!/bin/rm -rf /']` (although this syntax has its
  limits, prefer a whitelist).
- **`user:`, `authorized_key:` and `sudoers:` modules**: together, they cover
  the arrival of a team member (account, SSH access, sudo rights).

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/modules-utilisateurs/sudoers/lab.yml

# Lint your challenge solution
ansible-lint labs/modules-utilisateurs/sudoers/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/modules-utilisateurs/sudoers/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.
