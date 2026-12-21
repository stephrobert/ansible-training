# Lab 21 — `loop:` loops (`loop_control`, `dict2items`)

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

🔗 [**Ansible loops: loop, loop_control, dict2items**](https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/)

`loop:` is the modern directive (Ansible 2.5+) to repeat a task over a **list**
or a **dict** (via `dict2items`). It replaces the old `with_items:`,
`with_dict:`, `with_*` forms (lab 22). `loop_control:` lets you adjust the display
(`label`), the pause (`pause`), the index (`index_var`), and the loop variable
(`loop_var`). It is the basis of any playbook that creates several resources:
users, packages, services, files.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Loop** over a simple list and a list of dicts.
2. **Use** `loop_control: label:` to make the console output readable.
3. **Create** or **remove** a resource depending on a flag in the list.
4. **Summarize** a list with `selectattr`, `map`, `sort` and `join`.
5. **Loop** over a dict via `dict2items`.
6. **Retrieve** the index with `loop_control: index_var:`.
7. **Diagnose** a case where `item` is ambiguous (nested loop).

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
```

## 📚 Exercise 1 — Simple loop over a list of strings

Create `lab.yml`:

```yaml
---
- name: Demo loop simple
  hosts: db1.lab
  become: true
  vars:
    fruits: [pomme, banane, cerise]
  tasks:
    - name: Creer un fichier par fruit
      ansible.builtin.copy:
        content: "Fruit : {{ item }}\n"
        dest: "/tmp/loop-fruit-{{ item }}.txt"
        mode: "0644"
      loop: "{{ fruits }}"
```

**Run it**:

```bash
ansible-playbook labs/ecrire-code/boucles-loop/lab.yml
```

🔍 **Observation**: 3 iterations, 3 files created. The console output shows
`[item=pomme]`, `[item=banane]`, `[item=cerise]`: for this simple structure,
it is readable. On dicts, you will need `loop_control: label:`.

## 📚 Exercise 2 — List of dicts, `label` and `when`

Each list element can carry several fields. Here `nom` is the group name and
`actif` says whether the group is still in use. Replace the contents of
`lab.yml`:

```yaml
---
- name: Keep the groups up to date
  hosts: db1.lab
  become: true
  vars:
    groupes:
      - { nom: atelier_compta, gid: 4101, actif: true }
      - { nom: atelier_stages, gid: 4102, actif: true }
      - { nom: atelier_ventes, gid: 4103, actif: false }
  tasks:
    - name: Create the groups
      ansible.builtin.group:
        name: "{{ item.nom }}"
        gid: "{{ item.gid }}"
        state: present
      loop: "{{ groupes }}"
```

**Run** the playbook, as in exercise 1. The three groups are created, and each line prints
the whole dict:

```text
changed: [db1.lab] => (item={'nom': 'atelier_compta', 'gid': 4101, 'actif': True})
```

**Your turn.** Add two settings to the task, at the same level as `loop:`:

1. a `loop_control:` with a `label:` that prints only the group name;
2. a `when:` that keeps only the groups whose `actif` is true.

Before running it again, answer this: will the `atelier_ventes` group disappear
from db1.lab?

```text
ok: [db1.lab] => (item=atelier_compta)
ok: [db1.lab] => (item=atelier_stages)
skipping: [db1.lab] => (item=atelier_ventes)
```

Check on the machine:

```bash
ansible db1.lab -m ansible.builtin.command -a "getent group atelier_ventes"
```

🔍 **Observation**: the `atelier_ventes` group is **still there**. With `when:`,
Ansible skips the element: it creates nothing, but removes nothing either.

## 📚 Exercise 3 — Remove what is no longer active

To remove a group, you need a task that asks for its absence.

**Your turn.** Add a second task to `lab.yml`. It walks the same list and uses
the same module, with two differences:

- `state: absent` (`gid:` is no longer needed);
- a reversed condition: `when: not item.actif`.

Run it again. The second task must give:

```text
skipping: [db1.lab] => (item=atelier_compta)
skipping: [db1.lab] => (item=atelier_stages)
changed: [db1.lab] => (item=atelier_ventes)
```

The `getent` command from exercise 2 now fails: the group no longer exists. Run
the playbook once more: nothing changes any more.

🔍 **Observation**: the list decides everything. To remove another group, you
set its `actif` to `false`, without touching the tasks. Never write the name of
the group to remove in the task: you would have to edit it at every departure.

## 📚 Exercise 4 — Summarize a list with filters

A filter transforms a value. Filters are chained with `|`, each one receiving
the result of the previous one. Here `prenom` is a first name. Replace the
contents of `lab.yml`:

```yaml
---
- name: Summarize a list
  hosts: db1.lab
  gather_facts: false
  vars:
    equipe:
      - { prenom: zoe, present: true }
      - { prenom: marc, present: false }
      - { prenom: lea, present: true }
  tasks:
    - name: Show the summary
      ansible.builtin.debug:
        msg: "{{ equipe | selectattr('present') | list }}"
```

Run it: two elements remain, `zoe` and `lea`, with all their fields.

**Your turn.** Add the filters one by one, and run it again each time:

| Filter to append | What it does | Result |
| --- | --- | --- |
| `selectattr('present')` | keeps the elements where `present` is true | two dicts |
| `map(attribute='prenom')` | keeps only the `prenom` field | `zoe`, `lea` |
| `sort` | sorts | `lea`, `zoe` |
| `join(' + ')` | assembles a single string | `lea + zoe` |

Put each filter in place of the final `| list`, which is no longer useful once
`sort` or `join` ends the chain.

🔍 **Observation**: `rejectattr('present')` does the opposite of `selectattr`. Try it:
only `marc` remains.

## 📚 Exercise 5 — Loop over a dict with `dict2items`

`loop:` wants a **list**. To loop over a **dict**, you use the
`dict2items` filter which converts `{a: 1, b: 2}` into `[{key: a, value: 1}, {key: b, value: 2}]`.

```yaml
- name: Demo loop sur dict
  hosts: db1.lab
  become: true
  vars:
    ports:
      nginx: 80
      redis: 6379
      postgresql: 5432
  tasks:
    - name: Creer un fichier par service / port
      ansible.builtin.copy:
        content: "{{ item.key }} ecoute sur le port {{ item.value }}\n"
        dest: "/tmp/loop-port-{{ item.key }}.txt"
        mode: "0644"
      loop: "{{ ports | dict2items }}"
      loop_control:
        label: "{{ item.key }}={{ item.value }}"
```

🔍 **Observation**: `item.key` = `nginx/redis/postgresql`, `item.value` = `80/6379/5432`.
The `label:` shows `(item=nginx=80)`.

**Your turn.** Remove `| dict2items` and run it again. Ansible rejects the dict
and says so in its message: `it requires a list`. Put the filter back.

## 📚 Exercise 6 — `index_var` and `pause`

```yaml
- name: Demo index_var et pause
  hosts: db1.lab
  become: true
  vars:
    items_list: [un, deux, trois, quatre, cinq]
  tasks:
    - name: Iteration avec index
      ansible.builtin.copy:
        content: "Item {{ idx }} : {{ item }}\n"
        dest: "/tmp/loop-indexed-{{ idx }}.txt"
        mode: "0644"
      loop: "{{ items_list }}"
      loop_control:
        label: "{{ idx }}/{{ items_list | length }}"
        index_var: idx
        pause: 1
```

🔍 **Observation**:

- **`index_var: idx`** = name of the index variable (by default, not exposed). Lets you
  generate unique names `loop-indexed-0.txt`, `loop-indexed-1.txt`, etc.
- **`pause: 1`** = wait of 1 second **between each iteration**. Useful for
  rate-limited API calls, or long operations to spread out.

**Your turn.** The index starts at 0. Change the `label:` to show `1/5`, `2/5`,
up to `5/5`.

## 📚 Exercise 7 — Nested loop and `loop_var`

A task carries only **one** `loop:`. To walk « every user, and for each user
every file », you must either turn the double loop into a single one, or hand
the inner loop to a task file. Note that `loop` is **not** a `block:` keyword.
Putting `loop:` on a `block` fails with `'loop' is not a valid attribute for a
Block`.

**Idiomatic form: the `subelements` filter.** It builds a single list of
`[user, file]` pairs. Inside the loop, `item.0` is the user and `item.1` the
file. Before running it, count how many iterations the loop will do:

```yaml
- name: Demo nested loop with subelements
  hosts: db1.lab
  become: true
  vars:
    users:
      - { name: alice, files: [.bashrc, .vimrc] }
      - { name: bob, files: [.bashrc] }
  tasks:
    - name: Show each user/file pair
      ansible.builtin.debug:
        msg: "User {{ item.0.name }}, file {{ item.1 }}"
      loop: "{{ users | subelements('files') }}"
      loop_control:
        label: "{{ item.0.name }}/{{ item.1 }}"
```

**Second form: `include_tasks` and `loop_var`.** When the inner loop must
carry several tasks, the outer task includes a task file in a loop, and that
file holds its own loop. Both loops would use `item`: `loop_var` renames the
one of each level. Create `fichiers-user.yml` next to `lab.yml`:

```yaml
- name: Inner loop over the current user's files
  ansible.builtin.debug:
    msg: "User {{ user_item.name }}, file {{ file_item }}"
  loop: "{{ user_item.files }}"
  loop_control:
    loop_var: file_item
```

Then, in `lab.yml`, the outer task:

```yaml
  tasks:
    - name: Outer loop over the users
      ansible.builtin.include_tasks: fichiers-user.yml
      loop: "{{ users }}"
      loop_control:
        loop_var: user_item
        label: "{{ user_item.name }}"
```

🔍 **Observation**: with `subelements`, there are three iterations. A single loop is enough and `item` is
never ambiguous. With `include_tasks`, `loop_var: user_item` renames the outer
loop's `item` and `loop_var: file_item` renames the inner one. Without these
renamings, Ansible warns that the loop variable `item` is already in use, and
the inner loop shadows the outer one.

## 📚 Exercise 8 — The trap: `loop` rejects a string

`loop:` only accepts a **list**. A variable that holds a single name is often
written as a plain string:

```yaml
---
- name: Loop over a string
  hosts: db1.lab
  gather_facts: false
  vars:
    paquets: "abc"
  tasks:
    - name: Show each package
      ansible.builtin.debug:
        msg: "Package: {{ item }}"
      loop: "{{ paquets }}"
```

Run it: the task fails, and the message says what `loop` received.

```text
fatal: [db1.lab]: FAILED! => {"msg": "Invalid data passed to 'loop', it requires a list, got this instead: abc. Hint: If you passed a list/dict of just one element, try adding wantlist=True to your lookup invocation or use q/query instead of lookup."}
```

With a more recent Ansible version, the text changes
(``The `loop` value must resolve to a 'list', not 'str'``), but the cause is the same.

**Your turn.** First fix the data: write `paquets: ["abc"]`. The loop does one
iteration.

If you do not control the variable, accept both forms in the loop:

```yaml
loop: "{{ [paquets] | flatten }}"
```

🔍 **Observation**: `[paquets]` puts the value in a list. If it was already a
list, `flatten` removes the extra level. Try it with `"abc"`, then with
`["abc", "def"]`: one iteration, then two.

## 🧹 Clean up the exercises

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/loop-*.txt"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_compta state=absent"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_stages state=absent"
```

## 🔍 Observations to note

- **`loop:`** is the recommended form since Ansible 2.5, in place of the older `with_*`.
- **`loop_control: label:`** is **mandatory in practice** on loops over dicts.
- **`when:`** skips an element, it removes nothing: to remove, you need a `state: absent` task.
- **`selectattr`**, **`map`**, **`sort`** and **`join`** build a summary from the list.
- **`dict2items`** converts a dict into a `[{key, value}]` list to loop over.
- **`index_var:`** + **`pause:`** = useful options for pacing and identification.
- **`subelements`** flattens a double loop into a single one; **`loop_var:`** tells the two levels of a looped `include_tasks` apart.
- **`loop:`** rejects a string or a dict: it needs a list.

## 🤔 Reflection questions

1. You want to create `/etc/myapp/conf.d/<name>.conf` files from a
   list of dicts `{name, content}`. How do you articulate `loop:`, `template:`,
   and `loop_control:`?

2. A colleague writes `paquets: nginx` instead of `paquets: [nginx]`. Would you
   rather fix the data, or accept both forms in the loop? Why?

3. You loop over 100 packages with `package:` + `loop:`. It is slow. Why
   is `package: name: [...]` (without loop) much faster?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`loop_control: extended: true`**: exposes `ansible_loop` with
  `index`, `index0`, `first`, `last`, `length`, `revindex`, `previtem`, `nextitem`.
  Very useful for conditional Jinja2 templates (last item without a comma, etc.).
- **`until:` + `retries:` + `delay:`**: retry of a task until a condition is
  satisfied. Different from `loop:` (which iterates over data).
- **Flatten pattern**: `loop: "{{ [list1, list2] | flatten }}"` to merge
  several lists into a single loop.
- **`subelements`**: loop over **sub-elements** of a list of dicts,
  equivalent of the SQL `JOIN`. See lab 22 (with-deprecated) for the migration from
  `with_subelements`.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/boucles-loop/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/boucles-loop/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.
