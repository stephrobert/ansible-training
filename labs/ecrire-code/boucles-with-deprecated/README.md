# Legacy `with_*` loops (to migrate to `loop:`)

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
> [root README](../../../README.md#-démarrage-rapide) for the details).

## 🧠 Recap

🔗 [**Legacy Ansible loops: with_items, with_dict, migration to loop:**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-with-deprecated/) (in French)

Before Ansible 2.5, you used `with_items:`, `with_dict:`, `with_subelements:`,
`with_fileglob:`, `with_nested:`, etc. Since 2.5, **`loop:`** combined with **Jinja2
filters** (`dict2items`, `subelements`, `product`) is the recommended form for
most use cases. The `with_*` are **not deprecated**: the Ansible documentation
states that they remain valid. You will meet them in many existing playbooks.
This lab shows how to read them and convert them.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Recognize** the main forms `with_items`, `with_dict`, `with_subelements`,
   `with_fileglob`, `with_nested`.
2. **Migrate** each form to its `loop:` + Jinja2 filter equivalent.
3. **Tell** what `ansible-lint --fix` fixes, and why it does not do the migration.
4. **Diagnose** the rare cases where the migration changes the semantics.
5. **Check** that the items walked stay the same after the conversion.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.shell -a "rm -rf /tmp/legacy-* /tmp/loop-*"
```

## 📚 Exercise 1 — `with_items` → `loop:` (the simplest)

Create the file `labs/ecrire-code/boucles-with-deprecated/lab.yml` with this
content. Every exercise uses it:

```yaml
---
- name: Compare with and loop
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Older form with_items
      ansible.builtin.file:
        path: "/tmp/legacy-{{ item }}"
        state: directory
        mode: "0755"
      with_items: [journaux, sauvegardes, rapports]

    - name: Modern form loop
      ansible.builtin.file:
        path: "/tmp/loop-{{ item }}"
        state: directory
        mode: "0755"
      loop: [journaux, sauvegardes, rapports]
```

**Run it**:

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/lab.yml
```

🔍 **Observation**: on a simple list, the **two forms** make the same
iterations, and each one creates three directories.

**Run** the same command again. The directories already exist: each task
shows `ok` instead of `changed`, and the `PLAY RECAP` shows `changed=0`.
A playbook that changes nothing on the second run is **idempotent**.
`dsoxlab check` runs the challenge solution again to check it.

**One difference to know**: `with_items` opens the lists placed inside the
list, `loop` does not. Add these two tasks at the end of the file:

```yaml
    - name: Lists in a list with with_items
      ansible.builtin.debug:
        msg: "{{ item }}"
      with_items: [[lundi, mardi], [samedi]]

    - name: Lists in a list with loop
      ansible.builtin.debug:
        msg: "{{ item }}"
      loop: [[lundi, mardi], [samedi]]
```

Before running it, predict the number of iterations of each task.

- `with_items`: three iterations, `lundi`, `mardi`, `samedi`.
- `loop`: two iterations, `['lundi', 'mardi']` then `['samedi']`.

To get the `with_items` result back, replace the `loop:` line of the last task:

```yaml
      loop: "{{ [['lundi', 'mardi'], ['samedi']] | flatten(levels=1) }}"
```

## 📚 Exercise 2 — `with_dict` → `loop: + dict2items`

Add this task at the end of `lab.yml`:

```yaml
    - name: Directories with with_dict
      ansible.builtin.file:
        path: "/tmp/legacy-{{ item.key }}"
        state: directory
        mode: "{{ item.value }}"
      with_dict:
        prive: "0700"
        partage: "0755"
```

`with_dict` walks a dictionary. On each iteration, `item.key` holds the key and
`item.value` the value.

**Your turn.** Right after it, write the same task with `loop:`, to create
`/tmp/loop-prive` and `/tmp/loop-partage` with the same permissions. `loop:`
wants a **list**: the `dict2items` filter turns the dictionary into a list of
pairs `[{key: prive, value: "0700"}, ...]`. Run it, then compare the permissions:

```bash
ansible db1.lab -m ansible.builtin.shell -a "ls -ld /tmp/legacy-p* /tmp/loop-p*"
```

**Answer**, to read after your attempt:

```yaml
    - name: Directories with loop and dict2items
      ansible.builtin.file:
        path: "/tmp/loop-{{ item.key }}"
        state: directory
        mode: "{{ item.value }}"
      loop: "{{ {'prive': '0700', 'partage': '0755'} | dict2items }}"
```

**Make the output readable.** Look at the line printed on each iteration:
Ansible writes the whole pair, `(item={'key': 'prive', 'value': '0700'})`. Add
these lines to your task, at the same level as `loop:`, then run it again:

```yaml
      loop_control:
        label: "{{ item.key }}"
```

🔍 **Observation**: the line becomes `(item=prive)`. `label` only changes the
display, not the data being walked.

## 📚 Exercise 3 — `with_fileglob` → `loop: + query('fileglob')`

First create a file to copy. Ansible looks for `files/` next to the playbook:

```bash
mkdir labs/ecrire-code/boucles-with-deprecated/files
touch labs/ecrire-code/boucles-with-deprecated/files/app.conf
```

Add these two tasks to the **first** play, the one from exercise 1:

```yaml
    - name: Copy with with_fileglob
      ansible.builtin.copy:
        src: "{{ item }}"
        dest: "/tmp/legacy-glob-{{ item | basename }}"
        mode: "0644"
      with_fileglob:
        - "files/*.conf"

    - name: Copy with loop and query
      ansible.builtin.copy:
        src: "{{ item }}"
        dest: "/tmp/loop-glob-{{ item | basename }}"
        mode: "0644"
      loop: "{{ query('fileglob', 'files/*.conf') }}"
```

🔍 **Observation**: `with_fileglob:` is replaced by **`query('fileglob', ...)`**
which returns a list of paths. **`query`** is preferred over **`lookup`** here because
it **always returns a list** (even an empty one), which `loop:` requires.

Here the conversion brings nothing: the Ansible documentation advises keeping
`with_fileglob:`, which is easier to read.

## 📚 Exercise 4 — `with_subelements` → `loop: + subelements`

Each user has several SSH keys. You need one iteration **per key**, while
keeping the user name. Add this second play at the end of `lab.yml`, with no
indentation on the left:

```yaml
- name: Walk a list inside a list
  hosts: db1.lab
  gather_facts: false
  vars:
    users:
      - name: alice
        ssh_keys:
          - "ssh-ed25519 AAAA1 alice-laptop"
          - "ssh-ed25519 AAAA2 alice-server"
      - name: bob
        ssh_keys:
          - "ssh-ed25519 BBBB1 bob-laptop"
  tasks:
    - name: Keys with with_subelements
      ansible.builtin.debug:
        msg: "{{ item.0.name }} : {{ item.1 }}"
      with_subelements:
        - "{{ users }}"
        - ssh_keys
```

Run it and count the iterations: three, one per key. `item.0` is the user,
`item.1` is their key.

**Your turn.** Right after it, write the same task with `loop:`. The filter is
called `subelements`. It applies to `users` and takes the name of the key to
walk between parentheses.

**Answer**, to read after your attempt:

```yaml
    - name: Keys with loop and subelements
      ansible.builtin.debug:
        msg: "{{ item.0.name }} : {{ item.1 }}"
      loop: "{{ users | subelements('ssh_keys') }}"
```

🔍 **Observation**: `subelements` produces a **list of pairs**, a user and one
of their keys:

```text
[
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA1 alice-laptop"),
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA2 alice-server"),
  ({name: bob, ssh_keys: [...]}, "ssh-ed25519 BBBB1 bob-laptop"),
]
```

The iterations and `item.1` are the same in both forms. **`item.0` differs**:
`with_subelements` removes the walked key from it (here `ssh_keys`), the
`subelements` filter keeps it. Print `item.0` in both tasks to see it.

## 📚 Exercise 5 — Check that the items are the same

Counting the iterations is not enough: you must compare the **items**. `register`
keeps the result of a task. For a loop, `results` holds one entry per iteration,
and each entry keeps its item under the `item` key.

In the second play, add `register: old` to the `with_subelements` task and
`register: new` to the `loop` task, at the same level as `ansible.builtin.debug:`.
Then add this task at the end of the file:

```yaml
    - name: Compare the items walked
      ansible.builtin.debug:
        msg: "{{ before == after }}"
      vars:
        before: "{{ old.results | map(attribute='item') | list }}"
```

**Your turn.** Under `before:`, add an `after:` line that reads `new` the
same way. As long as it is missing, the task fails: `after` is not
defined.

Before you run it, predict the result: `true` or `false`? Read the end of
exercise 4 again to answer.

**Answer**, to read after your attempt:

```yaml
        after: "{{ new.results | map(attribute='item') | list }}"
```

The result is `false`: `item.0` does not hold the same content in the two forms.

**Your turn.** The task only uses `item.0.name` and `item.1`. Compare the SSH keys
only: replace `'item'` with `'item.1'` in both lines, then run it again. The
result becomes `true`.

🔍 **Observation**: the migration is right if the values **used by the task** are
the same, in the same order. If the task had read `item.0.ssh_keys`, its
behaviour would have changed.

## 📚 Exercise 6 — `with_nested` → `loop: + product | list`

Add these two tasks at the end of `lab.yml`:

```yaml
    - name: Combinations with with_nested
      ansible.builtin.debug:
        msg: "{{ item.0 }} et {{ item.1 }}"
      with_nested:
        - [a, b]
        - [1, 2]
      # Iterations : (a,1), (a,2), (b,1), (b,2)

    - name: Combinations with loop and product
      ansible.builtin.debug:
        msg: "{{ item.0 }} et {{ item.1 }}"
      loop: "{{ ['a', 'b'] | product([1, 2]) | list }}"
```

🔍 **Observation**: `product` (Jinja2 filter) produces the **cartesian product**:
all the combinations. Handy for: **users × hosts**, **services × environments**.

## 📚 Exercise 7 — What `ansible-lint` does, and what it does not

Will `ansible-lint` report your `with_*` and convert them? Check it on a copy:

```bash
cd labs/ecrire-code/boucles-with-deprecated
cp lab.yml copie.yml
ansible-lint copie.yml
ansible-lint --fix copie.yml
diff lab.yml copie.yml
rm copie.yml
cd $ANSIBLE_TRAINING
```

🔍 **Observation**: no message mentions `with_items` or `with_dict`, and `--fix`
leaves them as they are. `ansible-lint` has no rule on this subject. It may
report or fix something else in your file, such as a module written without its
full name, or spacing.

So the migration is done by hand:

1. find the `with_*`: `grep -rn "with_" labs/ecrire-code/`;
2. convert one task at a time;
3. run the playbook again and compare the items walked before and after.

## 📚 Exercise 8 — The trap: `with_random_choice`

`with_random_choice:` picks **one** random element from a list. It does not walk
the list:

```yaml
    - name: Pick with with_random_choice
      ansible.builtin.debug:
        msg: "Item: {{ item }}"
      with_random_choice: [nginx, redis, mariadb]
```

The `random` filter makes the same pick. No loop is needed:

```yaml
    - name: Pick with the random filter
      ansible.builtin.debug:
        msg: "Item: {{ ['nginx', 'redis', 'mariadb'] | random }}"
```

**Your turn.** A colleague suggests
`loop: "{{ ['nginx', 'redis', 'mariadb'] | random | list }}"`. Try their version.

🔍 **Observation**: the loop prints the **letters** of the picked word, `n`,
`g`, `i`, `n`, `x`. `random` returns a string, and `list` splits it. To keep a
loop, put the pick between brackets:

```yaml
      loop: "{{ [['nginx', 'redis', 'mariadb'] | random] }}"
```

## 🧹 Clean up the exercises

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -rf /tmp/legacy-* /tmp/loop-*"
rm labs/ecrire-code/boucles-with-deprecated/files/app.conf
rmdir labs/ecrire-code/boucles-with-deprecated/files
```

## 🔍 Observations to note

- **`loop:`** is recommended for most use cases since Ansible 2.5. The `with_*` remain valid.
- **`with_items:`** opens one list level → **`loop: + flatten(levels=1)`** if the list contains others.
- **`with_dict:`** → **`loop: + dict2items`**.
- **`loop_control: label`** chooses what is printed on each iteration.
- **`with_fileglob:`**: keep it, or **`loop: + query('fileglob', ...)`**.
- **`with_subelements:`** → **`loop: + subelements`** (Jinja2 filter).
- **`with_nested:`** → **`loop: + product | list`**.
- **`with_random_choice:`** → **`random`** filter, no loop.
- **`ansible-lint`** does not report the `with_*` and does not convert them.

## 🤔 Reflection questions

1. Why does Ansible keep the `with_*`? What would their removal cost existing
   playbooks?

2. The form `with_items: "{{ packages }}"` (with interpolation) has worked for a
   long time. The form `loop: "{{ packages }}"` too. What is the **technical
   difference** between the two? (hint: see the `lookup` plugin concept).

3. You pick up a playbook with 50 `with_*`. Which ones do you convert first? How
   do you check that nothing changed?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`with_first_found`**: it does not loop over every element, it stops at the
  first file found. Look up `first_found` in the documentation before converting
  it.
- **Existing code**: convert when you are already changing the task. A playbook
  that works with `with_*` does not need an urgent rewrite.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/boucles-with-deprecated/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.
