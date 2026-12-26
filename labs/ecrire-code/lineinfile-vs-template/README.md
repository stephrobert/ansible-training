# Lab 30 — `lineinfile:` vs `template:` (when to use which)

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

🔗 [**lineinfile vs template in Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/lineinfile-vs-template/) (in French)

Two modules to **modify config files**, two opposite philosophies:

- **`lineinfile:`** = line-by-line surgery. You do **not own** the whole file:
  you add/modify **1 or 2 lines** targeted by regex. Keeps the rest intact.
- **`template:`** = full rewrite. You **own** the file: you regenerate everything
  from a Jinja2 template.

Choosing the wrong module leads to **two different problems**:

- `lineinfile:` on 20 lines → 20 tasks, fragile regexes, unreadable.
- `template:` on a file you do not own → you overwrite the modifications of the
  user or of other tools.

The exercises work on the `sauvegarde.lab` entry of `/etc/hosts` and on a
`/etc/rapport.ini` file. The challenge uses the same gestures on other files.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Add** a line with `lineinfile:` without touching the rest of the file.
2. **Replace** a line with a `regexp:` on the part that does not change.
3. **Generate** a whole file with `template:` from variables.
4. **See** that a `template:` erases what another tool added.
5. **Choose** between `lineinfile:`, `blockinfile:` and `template:`.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -m ansible.builtin.command -a "cat /etc/hosts"
```

Note the lines already in `/etc/hosts`: they must all survive the exercises.

All exercises go in `labs/ecrire-code/lineinfile-vs-template/lab.yml`, a play
on `db1.lab` with `become: true`.

## 📚 Exercise 1 — Add a line with `lineinfile:`

Write an `ansible.builtin.lineinfile` task that adds the line
`192.168.99.50 sauvegarde.lab` to `/etc/hosts`, with only `path:` and `line:`.

Run the playbook twice, then read the file again:

```bash
ansible-playbook labs/ecrire-code/lineinfile-vs-template/lab.yml
ansible-playbook labs/ecrire-code/lineinfile-vs-template/lab.yml
ansible db1.lab -m ansible.builtin.command -a "grep -n sauvegarde /etc/hosts"
```

The task is `changed` then `ok`, and the line shows only once. Without
`regexp:`, `lineinfile` looks for the **exact** line: if it exists, it does
nothing. The other lines of the file did not move.

## 📚 Exercise 2 — Change the line: the trap without `regexp:`

The backup server changes address. In your task, replace `192.168.99.50` with
`192.168.99.51`, still without `regexp:`, and run again.

```bash
ansible db1.lab -m ansible.builtin.command -a "grep -n sauvegarde /etc/hosts"
```

```text
18:192.168.99.50 sauvegarde.lab
19:192.168.99.51 sauvegarde.lab
```

The new line did not exist as such: `lineinfile` **added** it, and the old one
stayed. The same name now points to two addresses. This is how a file fills
up with duplicates: not by replaying the same line, but by changing it
without saying which one to replace.

Add a `regexp:` that matches the part that does not change, the name:
`'\ssauvegarde\.lab$'`. Set the address to `192.168.99.52` and run again.

```text
18:192.168.99.50 sauvegarde.lab
19:192.168.99.52 sauvegarde.lab
```

The regexp replaced one line, the **last** one it matches. The duplicate on
line 18 is still there. To start clean, add before your task a task with the
same `regexp:` and `state: absent`: it removes **every** matched line. Run
twice: only one line remains, and the second run is `ok`.

Then remove that `state: absent` task, or your playbook deletes and rewrites
the line on every run.

## 📚 Exercise 3 — Generate a whole file with `template:`

`/etc/rapport.ini` belongs to your application: nobody else writes it. It is
generated whole. Add these variables to the play:

```yaml
  vars:
    rapport:
      dossier: /var/lib/rapport
      frequence: quotidienne
```

Create `labs/ecrire-code/lineinfile-vs-template/templates/rapport.ini.j2`,
which must produce:

```ini
[rapport]
dossier = /var/lib/rapport
frequence = quotidienne

[envoi]
destinataire = ops@example.org
```

The first two values come from the variables, with `{{ rapport.dossier }}` and
`{{ rapport.frequence }}`. Add an `ansible.builtin.template` task with
`src: rapport.ini.j2`, `dest: /etc/rapport.ini` and `mode: "0644"`. The module
looks for `src` in the `templates/` folder next to the playbook.

Run twice: `changed` then `ok`.

## 📚 Exercise 4 — What `template:` does to an added line

A colleague adds a delay to the file, with `lineinfile`:

```bash
ansible db1.lab -b -m ansible.builtin.lineinfile -a "path=/etc/rapport.ini regexp='^delai\s*=' line='delai = 30'"
ansible db1.lab -m ansible.builtin.command -a "cat -n /etc/rapport.ini"
```

The key was missing: `lineinfile` added it **at the end of the file**, so in
the `[envoi]` section, whatever section was meant. The module does not know
the INI structure.

Now run your playbook again, then read the file. The `template` task is
`changed`, and the `delai = 30` line is **gone**: the template rewrites the
whole file on any difference. That is intended for a file you own. It is an
incident for a shared file: on `/etc/hosts`, a template would erase the lines
others put there.

To keep this delay, add it to the template, never by hand.

## 📚 Exercise 5 — Choose the module

| Case | Module |
|---|---|
| One line in a file others also write (`/etc/hosts`) | `lineinfile:` |
| A few related lines in a shared file | `blockinfile:` |
| A file you own entirely (`/etc/rapport.ini`) | `template:` |

For each of these files on `db1.lab`, write in a comment of `lab.yml` the
module you would choose and why:

- `/etc/sudoers.d/rapport`, a file you create for your application;
- `/etc/hosts`, where you must declare three servers;
- `/etc/ssh/sshd_config`, where you change a single directive.

## 🔍 Observations to note

- **Without `regexp:`**, replaying the same line does not add it twice;
  changing it adds it next to the old one.
- **The `regexp:`** matches what does not change (a key, a name), not the
  whole line.
- **One line replaced**: the last one matched. `state: absent` removes every
  matched line.
- **`template:`** rewrites the whole file: anything added elsewhere is gone on
  the next run.

## 🤔 Reflection questions

1. You add a rule to `/etc/sudoers` with `lineinfile:`. Why is
   `validate: 'visudo -cf %s'` essential?
2. You generate `/etc/hosts` with `template:` from `groups['all']`. What
   happens to the entries another tool put there?
3. You have five settings to put in `/etc/sysctl.conf`. Compare five
   `lineinfile:`, one `blockinfile:` and one `template:` that generates
   `/etc/sysctl.d/99-rapport.conf`.

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra
validation.

## 💡 Going further

- **`insertafter:`** / **`insertbefore:`** place an added line after or before
  a marker line, for example under `[envoi]`.
- **`ansible.builtin.replace`** replaces **every** occurrence of a pattern in a
  file, where `lineinfile` handles one line.
- **Drop-in file**: rather than editing a service's global file, drop your own
  file in its `.d/` folder with `template:`. You own that whole file without
  touching the others.

## 🧹 Cleanup

```bash
rm -f labs/ecrire-code/lineinfile-vs-template/lab.yml
rm -f labs/ecrire-code/lineinfile-vs-template/templates/rapport.ini.j2
dsoxlab clean ecrire-code-lineinfile-vs-template
```

`dsoxlab clean` removes the `sauvegarde.lab` lines from `/etc/hosts` and the
`/etc/rapport.ini` file, along with what the challenge put in place.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/lineinfile-vs-template/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/lineinfile-vs-template/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/lineinfile-vs-template/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.
