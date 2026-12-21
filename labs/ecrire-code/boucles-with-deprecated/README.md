# Lab 22 — Legacy `with_*` loops (to migrate to `loop:`)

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
5. **Apply** the mapping table to a provided legacy code.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/legacy-* /tmp/loop-*"
```

## 📚 Exercise 1 — `with_items` → `loop:` (the simplest)

```yaml
---
- name: Demo migration with_items
  hosts: db1.lab
  become: true
  tasks:
    - name: Forme legacy with_items
      ansible.builtin.copy:
        dest: "/tmp/legacy-{{ item }}.txt"
        content: "{{ item }}\n"
        mode: "0644"
      with_items: [pomme, banane, cerise]

    - name: Forme moderne loop
      ansible.builtin.copy:
        dest: "/tmp/loop-{{ item }}.txt"
        content: "{{ item }}\n"
        mode: "0644"
      loop: [pomme, banane, cerise]
```

**Run it**:

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/lab.yml
```

🔍 **Observation**: on a simple list, the **two forms** produce the same files.

**One difference to know**: `with_items` opens the lists placed inside the
list, `loop` does not. Replace both lists with `[[pomme, banane], [cerise]]` and
use `ansible.builtin.debug` with `msg: "{{ item }}"` instead of `copy`. Before
running it, predict the number of iterations of each task.

- `with_items`: three iterations, `pomme`, `banane`, `cerise`.
- `loop`: two iterations, `['pomme', 'banane']` then `['cerise']`.

To get the `with_items` result back, add `flatten(levels=1)`:

```yaml
loop: "{{ [['pomme', 'banane'], ['cerise']] | flatten(levels=1) }}"
```

## 📚 Exercise 2 — `with_dict` → `loop: + dict2items`

```yaml
- name: with_dict legacy
  ansible.builtin.copy:
    dest: "/tmp/legacy-port-{{ item.key }}.txt"
    content: "{{ item.key }} -> {{ item.value }}\n"
  with_dict:
    nginx: 80
    redis: 6379

- name: loop + dict2items moderne
  ansible.builtin.copy:
    dest: "/tmp/loop-port-{{ item.key }}.txt"
    content: "{{ item.key }} -> {{ item.value }}\n"
  loop: "{{ {'nginx': 80, 'redis': 6379} | dict2items }}"
```

🔍 **Observation**: `with_dict:` consumes a **dict directly**; `loop:` wants
a **list** so you go through `dict2items`, which produces
`[{key: nginx, value: 80}, ...]`. Identical output.

## 📚 Exercise 3 — `with_fileglob` → `loop: + query('fileglob')`

First create a file to copy. Ansible looks for `files/` next to the playbook:

```bash
mkdir labs/ecrire-code/boucles-with-deprecated/files
touch labs/ecrire-code/boucles-with-deprecated/files/app.conf
```

```yaml
- name: with_fileglob legacy
  ansible.builtin.copy:
    src: "{{ item }}"
    dest: "/tmp/legacy-glob-{{ item | basename }}"
  with_fileglob:
    - "files/*.conf"

- name: loop + query fileglob moderne
  ansible.builtin.copy:
    src: "{{ item }}"
    dest: "/tmp/loop-glob-{{ item | basename }}"
  loop: "{{ query('fileglob', 'files/*.conf') }}"
```

🔍 **Observation**: `with_fileglob:` is replaced by **`query('fileglob', ...)`**
which returns a list of paths. **`query`** is preferred over **`lookup`** here because
it **always returns a list** (even an empty one), which `loop:` requires.

Here the conversion brings nothing: the Ansible documentation advises keeping
`with_fileglob:`, which is easier to read.

## 📚 Exercise 4 — `with_subelements` → `loop: + subelements`

```yaml
- name: Demo subelements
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
    - name: with_subelements legacy
      ansible.builtin.debug:
        msg: "{{ item.0.name }} a la cle {{ item.1 }}"
      with_subelements:
        - "{{ users }}"
        - ssh_keys

    - name: loop + subelements moderne
      ansible.builtin.debug:
        msg: "{{ item.0.name }} a la cle {{ item.1 }}"
      loop: "{{ users | subelements('ssh_keys') }}"
```

🔍 **Observation**: `subelements` produces a **list of pairs `(parent, child)`**:

```
[
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA1 alice-laptop"),
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA2 alice-server"),
  ({name: bob, ssh_keys: [...]}, "ssh-ed25519 BBBB1 bob-laptop"),
]
```

The iterations and `item.1` are the same in both forms. **`item.0` differs**:
`with_subelements` removes the walked key from it (here `ssh_keys`), the
`subelements` filter keeps it. Print `item.0` in both tasks to see it.

## 📚 Exercise 5 — `with_nested` → `loop: + product | list`

```yaml
- name: with_nested legacy
  ansible.builtin.debug:
    msg: "{{ item.0 }} et {{ item.1 }}"
  with_nested:
    - [a, b]
    - [1, 2]
  # Iterations : (a,1), (a,2), (b,1), (b,2)

- name: loop + product moderne
  ansible.builtin.debug:
    msg: "{{ item.0 }} et {{ item.1 }}"
  loop: "{{ ['a', 'b'] | product([1, 2]) | list }}"
```

🔍 **Observation**: `product` (Jinja2 filter) produces the **cartesian product**:
all the combinations. Handy for: **users × hosts**, **services × environments**.

## 📚 Exercise 6 — What `ansible-lint` does, and what it does not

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

## 📚 Exercise 7 — The trap: `with_random_choice`

`with_random_choice:` picks **one** random element from a list. It does not walk
the list:

```yaml
- name: with_random_choice legacy
  ansible.builtin.debug:
    msg: "Item: {{ item }}"
  with_random_choice: [nginx, redis, mariadb]
```

The `random` filter makes the same pick. No loop is needed:

```yaml
- name: Random filter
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
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/legacy-* /tmp/loop-*"
rm labs/ecrire-code/boucles-with-deprecated/files/app.conf
rmdir labs/ecrire-code/boucles-with-deprecated/files
```

## 🔍 Observations to note

- **`loop:`** is recommended for most use cases since Ansible 2.5. The `with_*` remain valid.
- **`with_items:`** opens one list level → **`loop: + flatten(levels=1)`** if the list contains others.
- **`with_dict:`** → **`loop: + dict2items`**.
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
