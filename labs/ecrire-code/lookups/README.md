# Lab 17 — Lookups (retrieve external data)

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

🔗 [**Ansible lookups: file, env, password, vars, hashi_vault**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/lookups/) (in French)

A **lookup** retrieves a piece of data from a **source external** to the playbook: a
local file, an environment variable, a shell command, a generated password, a
secret stored in Vault. **The lookup runs on the machine that launches
`ansible-playbook`** (the control node), never on the managed host. That is the
big difference with a module. The syntax: `{{ lookup('plugin_name', arguments) }}`,
or `query('plugin_name', arguments)`, which always returns a list.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Read** the content of a local file with `lookup('file', ...)`.
2. **Retrieve** an environment variable with `lookup('env', ...)`.
3. **Run** a shell command on the control node with `lookup('pipe', ...)`.
4. **Generate** a password via `lookup('password', ...)`.
5. **Distinguish** `lookup` (one value, or a string joined by commas) from `query` (always a list).

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
mkdir -p labs/ecrire-code/lookups/files
```

## 📚 Exercise 1 — `lookup('file', ...)` read a local file

Create `labs/ecrire-code/lookups/files/welcome.txt` with two lines:

```text
Bienvenue sur le lab
Lookups Ansible
```

Create `labs/ecrire-code/lookups/lab.yml`:

```yaml
---
- name: Demo lookups
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Lire le fichier local et le poser sur db1
      ansible.builtin.copy:
        content: "{{ lookup('file', 'files/welcome.txt') }}"
        dest: /tmp/lookup-file.txt
        mode: "0644"
```

**Run** it, then read the file placed on db1:

```bash
ansible-playbook labs/ecrire-code/lookups/lab.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lookup-file.txt"
```

🔍 **Observation**: Ansible read `files/welcome.txt` **on your machine** and
placed its text in `content:`. The relative path starts from the playbook's
folder, not from the folder you run the command from.

**Difference with `copy: src:`**: `src:` sends the file as is. `lookup('file')`
returns its text, which you can insert into a variable or a template.

**Your turn**: replace `files/welcome.txt` with `files/absent.txt` and run it
again. Note the message: `Unable to access the file 'files/absent.txt': File not found`.
The error comes when the task runs. Then put the right name back.

## 📚 Exercise 2 — `lookup('env', ...)` environment variable

Add these tasks at the end of `tasks:`:

```yaml
    - name: Lire USER sur le control node
      ansible.builtin.debug:
        msg: "Vous etes connecte en tant que {{ lookup('env', 'USER') }}"

    - name: Variable d env avec repli si absente
      ansible.builtin.debug:
        msg: "MY_DEPLOY_KEY = {{ lookup('env', 'MY_DEPLOY_KEY') | default('non defini', true) }}"
```

Run the playbook again.

🔍 **Observation**: `USER` is your account on the control node, not an account
on db1. `MY_DEPLOY_KEY` does not exist: `env` returns an **empty string**,
without an error. `default('non defini', true)` treats that empty string as
missing.

**Your turn**: run it again with the variable set for a single command, and
check that the value is displayed:

```bash
MY_DEPLOY_KEY=secret123 ansible-playbook labs/ecrire-code/lookups/lab.yml
```

## 📚 Exercise 3 — `lookup('pipe', ...)` run a local command

Add these tasks at the end of `tasks:`:

```yaml
    - name: Nom court du control node
      ansible.builtin.debug:
        msg: "Lance depuis {{ lookup('pipe', 'hostname -s') }}"

    - name: Date du deploiement dans un fichier
      ansible.builtin.copy:
        content: "Deploiement du {{ lookup('pipe', 'date +%F') }}\n"
        dest: /tmp/lookup-pipe.txt
        mode: "0644"
```

Run the playbook again.

🔍 **Observation**: `pipe` runs the command in a shell **on the control node**
and returns its output. The play targets db1, but `hostname -s` prints the
name of your machine. The date is frozen at run time.

**Security**: the command goes through a shell, which interprets `$VAR`, `;`
or `$(...)`. Never paste a value that comes from outside into it. If you
cannot avoid it, pass it through the `quote` filter.

**Your turn**: add a task that prints `{{ lookup('pipe', 'echo $HOME') }}`.
The shell replaces `$HOME` with your home folder on the control node.

## 📚 Exercise 4 — `lookup('password', ...)` generate a password

Add these tasks at the end of `tasks:`:

```yaml
    - name: Generer ou relire le mot de passe de myapp
      ansible.builtin.set_fact:
        myapp_password: "{{ lookup('password', '/tmp/lookup-myapp-password.txt length=20 chars=ascii_letters,digits') }}"
      no_log: true

    - name: Poser le mot de passe sur db1
      ansible.builtin.copy:
        content: "DB_PASSWORD={{ myapp_password }}\n"
        dest: /tmp/lookup-password-marker.txt
        mode: "0600"
      no_log: true
```

Run the playbook **twice**, and compare the two checksums of the file placed
on db1:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sha256sum /tmp/lookup-password-marker.txt"
```

🔍 **Observation**:

- On the first run, `password` **generates** a password and writes it to
  `/tmp/lookup-myapp-password.txt`, on the control node.
- After that, it **reads** that file again: the checksum does not change, and
  the `copy` task returns `ok` instead of `changed`.
- That file holds the password **in clear text**. Never put it in a Git
  repository. A colleague who runs the playbook without that file generates
  another password.
- `no_log: true` keeps the password out of the output.

## 📚 Exercise 5 — `lookup` or `query`

Add these tasks at the end of `tasks:`:

```yaml
    - name: lookup lines
      ansible.builtin.debug:
        msg: "{{ lookup('lines', 'cat files/welcome.txt') }}"

    - name: query lines
      ansible.builtin.debug:
        msg: "{{ query('lines', 'cat files/welcome.txt') }}"
```

Run the playbook again.

🔍 **Observation**:

- `query('lines', ...)` returns a **list**: `['Bienvenue sur le lab', 'Lookups Ansible']`.
- `lookup('lines', ...)` returns a **string**: the two lines joined by a
  comma, `Bienvenue sur le lab,Lookups Ansible`.

**Rule**: `query` for a `loop:`, which needs a list. `lookup` to insert a
single value into a text.

**Your turn**: add a task that loops over the lines of the file and prints
each one with `msg: "Ligne : {{ item }}"`. Choose between `lookup` and
`query` for the `loop:`.

## 📚 Exercise 6 — The trap: a lookup runs **every time it is read**

Add these tasks at the end of `tasks:`:

```yaml
    - name: uuid, premiere lecture
      ansible.builtin.debug:
        msg: "uuid 1 : {{ lookup('pipe', 'uuidgen') }}"

    - name: uuid, seconde lecture
      ansible.builtin.debug:
        msg: "uuid 2 : {{ lookup('pipe', 'uuidgen') }}"
```

Run the playbook again.

🔍 **Observation**: the two UUIDs are **different**. Each `{{ lookup(...) }}`
runs the command again.

**Your turn**: freeze the value. Add an `ansible.builtin.set_fact` task that
stores `lookup('pipe', 'uuidgen')` in `deploy_uuid`, then two `debug` tasks
that print `{{ deploy_uuid }}`. Both then print the same UUID.

## 🔍 Observations to note

- **A lookup runs on the control node**, never on the managed host.
- **`query` always returns a list**; `lookup` joins several values with commas.
- **`lookup('file', ...)`** = the text of a local file, path relative to the playbook.
- **`lookup('env', ...)`** = an environment variable of the control node, empty if missing.
- **`lookup('pipe', ...)`** = the output of a command passed to a local shell.
- **`lookup('password', ...)`** = a password generated once, then read back from its file.
- **A lookup runs again every time it is read**: `set_fact` freezes its value.

## 🤔 Reflection questions

1. You want to inject the current **git commit SHA** into a file deployed on
   all the managed nodes for traceability. Lookup `file`, `env`, or `pipe`?

2. `lookup('password', '~/secrets.txt')` generates a persisted password. What
   is the **consequence** if several developers use this playbook from
   their machine? (hint: the file is local to the control node).

3. You want to read `/etc/passwd` from the **managed node** into an Ansible variable.
   `lookup('file', '/etc/passwd')` does not work (reads on the control node). What
   is the alternative?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`lookup('hashi_vault', 'secret=...')`**: retrieve a secret from HashiCorp
  Vault. Authentication via the `VAULT_TOKEN` env var.
- **`lookup('csvfile', ...)`**: extraction of a cell from a CSV, handy
  for business configs in a spreadsheet.
- **`lookup('template', ...)`**: render a Jinja2 template without deploying it,
  useful to pre-compute a file that you inject elsewhere.
- **`lookup('vars', 'dynamic_var_name')`**: dereference a variable whose
  name is itself dynamic (equivalent to `vars[var_name]`).
- **Custom plugin**: you can write your own lookup in Python (`plugins/lookup/mon_lookup.py`).

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/lookups/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/lookups/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/lookups/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-file.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-pipe.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-password-marker.txt state=absent"
rm /tmp/lookup-myapp-password.txt
```

The last command removes the clear-text password left on your machine.
