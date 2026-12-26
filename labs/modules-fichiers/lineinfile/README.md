# Lab — `lineinfile:` module (modify a line in a file)

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```

## 🧠 Recap

🔗 [**Ansible lineinfile module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-lineinfile/) (in French)

`ansible.builtin.lineinfile:` modifies **a single line** in an existing file:
add if absent, replace a line identified by a regexp, or remove. It is the basic
tool to **edit a configuration file** where you control just a few parameters:
`sshd_config`, `sudoers`, `/etc/hosts`, `/etc/sysctl.conf`.

**Key difference with `blockinfile:`**: `lineinfile:` = 1 line, `blockinfile:` = multi-line block with automatic markers.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Add** a line if absent, do nothing if present (idempotent).
2. **Replace** a line identified by a regexp.
3. **Remove** a line with `state: absent`.
4. **Validate** the syntax before writing (`validate: "sshd -t -f %s"`).
5. **Preserve** part of the line via `backrefs: true`.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.command -a "grep -nE 'LoginGraceTime|MaxSessions' /etc/ssh/sshd_config"
```

Both directives are commented out: sshd applies their default value.

```text
39:#LoginGraceTime 2m
43:#MaxSessions 10
```

All exercises go in the same file, `labs/modules-fichiers/lineinfile/lab.yml`.
Start from this skeleton. The handler restarts sshd when a task notifies it:

```yaml
---
- name: Exercices lineinfile
  hosts: db1.lab
  become: true
  tasks:
    # your tasks here

  handlers:
    - name: Restart sshd
      ansible.builtin.systemd_service:
        name: sshd
        state: restarted
```

## 📚 Exercise 1 — Add an idempotent line

Add an `ansible.builtin.lineinfile` task that writes the line
`net.ipv4.ip_forward=1` into `/etc/sysctl.conf`. The useful parameters are
`path:`, `line:` and `state: present`.

Run the playbook twice:

```bash
ansible-playbook labs/modules-fichiers/lineinfile/lab.yml
ansible-playbook labs/modules-fichiers/lineinfile/lab.yml
```

On the first run the task is `changed`, on the second it is `ok`: the line is
already there, the module does not add it a second time.

## 📚 Exercise 2 — Replace a line by regexp, with `validate`

Set `LoginGraceTime` to `1m`. The starting line is `#LoginGraceTime 2m`: your
regexp must match the line, commented out or not. Add a `lineinfile` task
with:

- `regexp: '^#?LoginGraceTime\s'`: `#?` accepts an optional `#` at the start
  of the line;
- `line: "LoginGraceTime 1m"`: the line that replaces the matched one;
- `validate: "sshd -t -f %s"`: sshd checks the file before it is written;
- `notify: Restart sshd`.

Run it, then check the value sshd loaded:

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "sshd -T | grep -i logingracetime"
```

sshd answers `logingracetime 60`, in seconds.

**Try 1**: replace `1m` with `deux-minutes` in `line:` and run again.
`validate` refuses the file, and the disk is not touched:

```text
failed to validate: rc:255 error:... invalid time value.
```

Put `1m` back.

**Try 2**: in a second task, set `regexp: '^LoginGraceTime\s+2m'` and
`line: "LoginGraceTime 90s"`. The line now holds `1m`, so the regexp matches
nothing: `lineinfile` **adds** the line at the end of the file. Look at the
result:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep -n LoginGraceTime /etc/ssh/sshd_config"
ansible db1.lab -b -m ansible.builtin.shell -a "sshd -T | grep -i logingracetime"
```

The file holds two active lines, and sshd still loads `60`: for this
directive, it keeps the **first** value it reads. A regexp that does not match
the target line replaces nothing, it creates a duplicate. Keep this task for
exercise 4.

## 📚 Exercise 3 — Keep part of the line with `backrefs`

Set `MaxSessions` to `4` while keeping the start of the line as it is. A
regexp can **capture** part of a line between parentheses, and `line:` gives
it back with `\g<1>`. This needs `backrefs: true`.

Write the task with:

- `regexp: '^#?(MaxSessions\s+).*$'`: group 1 captures the directive name and
  the spaces after it;
- `line: '\g<1>4'`, between single quotes;
- `backrefs: true`, `validate:` and `notify:` as in exercise 2.

After the run, line 43 reads `MaxSessions 4`. Had the starting line been
indented, the indentation captured by the group would have stayed.

**Try it**: copy the task, replacing `MaxSessions` with `MaxStartupz`, a
directive that does not exist in the file. The task is `ok` and nothing is
added: with `backrefs: true`, a regexp that matches nothing does **not**
create a line. Without `backrefs`, `lineinfile` would have added it at the end
of the file.

## 📚 Exercise 4 — Remove a line with `state: absent`

Remove what the previous exercises left behind:

- the `LoginGraceTime 90s` line from exercise 2;
- the `net.ipv4.ip_forward=1` line from exercise 1.

Change the two tasks involved: keep `path:`, replace `line:` with `regexp:`
(`'^LoginGraceTime 90s$'`, then `'^net\.ipv4\.ip_forward=1$'`) and set
`state: absent`. Delete the remaining "Try" tasks, then run twice. The second
run must show `changed=0`.

`state: absent` removes **every** line the regexp matches, not only the last
one.

## 🔍 Observations to note

- **Idempotence**: on the second run, every `lineinfile` task is `ok`. A task
  that stays `changed` has a regexp that does not match the line it just
  wrote.
- **One line replaced**: with `state: present`, only the last line matched by
  the regexp is replaced. With `state: absent`, they are all removed.
- **`validate:`**: the file is checked before it is written. A refused
  configuration never reaches the disk, and sshd is not restarted on it.
- **`sshd -T`** shows the configuration actually loaded. The file alone does
  not tell which line wins.

## 🤔 Reflection questions

1. When should you prefer `ansible.builtin.replace` (every occurrence of a
   pattern) or `ansible.builtin.template` (whole generated file) to
   `lineinfile`? Give one case for each.
2. Why does exercise 2 use `#?` in its regexp? What happens on the first run
   without it?
3. In exercise 2, what do you gain by putting `validate:` on a task that
   touches `sshd_config`, on a machine you only reach over SSH?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md). Validation runs with pytest:

```bash
pytest -v labs/modules-fichiers/lineinfile/challenge/tests/
```

## 💡 Going further

- **`backup: true`** keeps a timestamped copy of the file before each change.
- **`--check --diff`** shows what the playbook would change, without applying
  anything.
- Beyond a few lines to manage in the same file, a `template:` that generates
  the whole file is often easier to read.

## 🧹 Cleanup

```bash
rm labs/modules-fichiers/lineinfile/lab.yml
dsoxlab clean modules-fichiers-lineinfile
```

`dsoxlab clean` puts `LoginGraceTime`, `MaxSessions` and the challenge
directives back to their commented value, removes `AllowUsers` and the sysctl
line, then restarts sshd.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
ansible-lint labs/modules-fichiers/lineinfile/lab.yml
ansible-lint labs/modules-fichiers/lineinfile/challenge/solution.yml
ansible-lint --profile production labs/modules-fichiers/lineinfile/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows RHCE 2026 best practices.
