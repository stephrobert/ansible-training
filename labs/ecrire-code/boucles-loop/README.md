# `loop:` loops (`loop_control`, `dict2items`)

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repository is self-contained. The lab VMs must answer the
> Ansible ping. From the repository root:
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Five `pong` are expected: `localhost` and the four VMs. Otherwise, run at the
> repository root:
>
> ```bash
> mise install
> dsoxlab provision
> ```
>
> The details are in the [root README](../../../README.md#-démarrage-rapide).

## 🧠 Recap

🔗 [**Ansible loops: loop, loop_control, dict2items**](https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/)

`loop:` repeats a task over a **list**, or over a **dict** converted by
`dict2items`. It is the recommended form since Ansible 2.5. The `with_items:`,
`with_dict:` and other `with_*` forms remain valid. `loop_control:` sets the
display (`label`), the pause (`pause`), the index (`index_var`) and the name of
the loop variable (`loop_var`). It is the basis of any playbook that creates
several resources: users, packages, services, files.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Loop** over a simple list and a list of dicts.
2. **Use** `loop_control: label:` to make the console output readable.
3. **Create** or **remove** a resource based on a flag in the list.
4. **Summarize** a list with `selectattr`, `map`, `sort` and `join`.
5. **Loop** over a dict via `dict2items`.
6. **Get** the index with `loop_control: index_var:`.
7. **Diagnose** a case where `item` is ambiguous (nested loop).

## 🔧 Setup

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
```

## 📚 Exercise 1: simple loop over a list of strings

Create `labs/ecrire-code/boucles-loop/lab.yml`:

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

**Run**:

```bash
ansible-playbook labs/ecrire-code/boucles-loop/lab.yml
```

```text
TASK [Creer un fichier par fruit] **********************************************
changed: [db1.lab] => (item=pomme)
changed: [db1.lab] => (item=banane)
changed: [db1.lab] => (item=cerise)
```

🔍 **Observation**: three iterations, three files created. Each line shows the
value of `item`. For a list of strings, that is readable. On dicts, you will
need `loop_control: label:`.

## 📚 Exercise 2: list of dicts, `label` and `when`

Each element of the list can carry several fields. Replace the content of
`lab.yml`:

```yaml
---
- name: Tenir les groupes à jour
  hosts: db1.lab
  become: true
  vars:
    groupes:
      - { nom: atelier_compta, gid: 4101, actif: true }
      - { nom: atelier_stages, gid: 4102, actif: true }
      - { nom: atelier_ventes, gid: 4103, actif: false }
  tasks:
    - name: Créer les groupes
      ansible.builtin.group:
        name: "{{ item.nom }}"
        gid: "{{ item.gid }}"
        state: present
      loop: "{{ groupes }}"
```

**Run** the playbook, as in exercise 1. The three groups are created, and each
line shows the whole dict:

```text
changed: [db1.lab] => (item={'nom': 'atelier_compta', 'gid': 4101, 'actif': True})
```

**Your turn.** Add two settings to the task, at the same level as `loop:`:

1. a `loop_control:` with a `label:` that shows only the group name;
2. a `when:` that keeps only the groups whose `actif` is true.

Before running again, answer: will the `atelier_ventes` group disappear from
db1.lab?

```text
ok: [db1.lab] => (item=atelier_compta)
ok: [db1.lab] => (item=atelier_stages)
skipping: [db1.lab] => (item=atelier_ventes)
```

Check on the machine:

```bash
ansible db1.lab -m ansible.builtin.command -a "getent group atelier_ventes"
```

```text
db1.lab | CHANGED | rc=0 >>
atelier_ventes:x:4103:
```

🔍 **Observation**: the `atelier_ventes` group is **still there**. With
`when:`, Ansible skips the element: it creates nothing, but removes nothing
either.

## 📚 Exercise 3: remove what is no longer active

To remove a group, you need a task that asks for its absence.

**Your turn.** Add a second task to `lab.yml`. It walks the same list and uses
the same module, with two differences:

- `state: absent` (the `gid:` becomes useless);
- an inverted condition: `when: not item.actif`.

Run again. The second task must give:

```text
skipping: [db1.lab] => (item=atelier_compta)
skipping: [db1.lab] => (item=atelier_stages)
changed: [db1.lab] => (item=atelier_ventes)
```

The `getent` command of exercise 2 now fails, because the group no longer
exists:

```text
[ERROR]: Task failed: Module failed: The command exited with a non-zero return code.
Origin: <adhoc 'ansible.builtin.command' task>

{'action': 'ansible.builtin.command', 'args': {'_raw_params': 'getent group atelier_ventes'}, 'timeout': 0, [...]

db1.lab | FAILED | rc=2 >>
The command exited with a non-zero return code.
```

`rc=2` is the return code of `getent` when it does not find the group.

Run the playbook once more: the `PLAY RECAP` shows `changed=0`.

🔍 **Observation**: the list decides everything. To remove another group, you
set its `actif` to `false`, without touching the tasks. Never write the name of
the group to remove in the task: you would then have to edit it at every
departure.

**Your turn.** For an account, the module is `ansible.builtin.user`, and
removing the account does not necessarily remove its home directory. Find the
option that does:

```bash
ansible-doc ansible.builtin.user
```

In the pager, type `/` followed by a word to search, then Enter. `n` goes to the
next match, `q` quits.

<details>
<summary>Answer</summary>

The `remove` option:

```text
   remove  This only affects `state=absent', it attempts to remove
           directories associated with the user.
```

It only acts with `state: absent`.

</details>

## 📚 Exercise 4: summarize a list with filters

A filter transforms a value. Several filters follow each other with `|`, each
one receives the result of the previous one. Replace the content of `lab.yml`:

```yaml
---
- name: Résumer une liste
  hosts: db1.lab
  gather_facts: false
  vars:
    equipe:
      - { prenom: zoe, present: true }
      - { prenom: marc, present: false }
      - { prenom: lea, present: true }
  tasks:
    - name: Afficher le résumé
      ansible.builtin.debug:
        msg: "{{ equipe | selectattr('present') | list }}"
```

Run: two elements remain, `zoe` and `lea`, with all their fields.

`selectattr('present')` keeps the elements where `present` is true.

**Your turn.** Add the following filters one by one, each at the end of the
expression, right before `}}`. Leave the `| list` in place. Run again each
time:

| Filter to add at the end | What it does | Result |
| --- | --- | --- |
| `map(attribute='prenom')` | keeps only the `prenom` field | `zoe`, `lea` |
| `sort` | sorts | `lea`, `zoe` |
| `join(' + ')` | joins into a single string | `lea + zoe` |

The last step shows:

```text
ok: [db1.lab] => {
    "msg": "lea + zoe"
}
```

🔍 **Observation**: `rejectattr('present')` does the opposite of `selectattr`.
Try it: only `marc` remains.

## 📚 Exercise 5: loop over a dict with `dict2items`

`loop:` wants a **list**. To loop over a **dict**, use the `dict2items` filter,
which converts `{a: 1, b: 2}` into `[{key: a, value: 1}, {key: b, value: 2}]`.
Replace the content of `lab.yml`:

```yaml
---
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

```text
changed: [db1.lab] => (item=nginx=80)
changed: [db1.lab] => (item=redis=6379)
changed: [db1.lab] => (item=postgresql=5432)
```

🔍 **Observation**: `item.key` is `nginx`, `redis` then `postgresql`, and
`item.value` is `80`, `6379` then `5432`. The `label:` shows `(item=nginx=80)`.

**Your turn.** Remove `| dict2items` and run again. Before reading on, predict
what the message will complain about.

<details>
<summary>Answer</summary>

```text
[ERROR]: The `loop` value must resolve to a 'list', not 'dict'.
Origin: $ANSIBLE_TRAINING/labs/ecrire-code/boucles-loop/lab.yml:16:13

14         dest: "/tmp/loop-port-{{ item.key }}.txt"
15         mode: "0644"
16       loop: "{{ ports }}"
               ^ column 13

Provide a list of items/templates, or a template resolving to a list.

fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "The `loop` value must resolve to a 'list', not 'dict'."}
```

The full path of your repository appears in place of `$ANSIBLE_TRAINING`. The
message names the type received (`dict`), the file, the line and the column.
Put the filter back.

</details>

## 📚 Exercise 6: `index_var` and `pause`

Replace the content of `lab.yml`:

```yaml
---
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

- **`index_var: idx`** names the index of the iteration, which is not exposed
  without it. Here it builds unique names: `loop-indexed-0.txt`,
  `loop-indexed-1.txt`, etc.
- **`pause: 1`** waits one second **between two iterations**. Useful for an API
  that limits the number of calls, or to spread long operations.

**Your turn.** The index starts at 0, so the label shows `0/5` on the first
pass. Change the `label:` to show `1/5`, `2/5`, up to `5/5`:

```text
changed: [db1.lab] => (item=1/5)
changed: [db1.lab] => (item=2/5)
changed: [db1.lab] => (item=3/5)
changed: [db1.lab] => (item=4/5)
changed: [db1.lab] => (item=5/5)
```

## 📚 Exercise 7: nested loop and `loop_var`

A task carries **only one** `loop:`. To walk "each account, and for each one
each file", you must therefore hand the inner loop to a task file, or turn the
double loop into a single one. Careful: `loop` is **not** a keyword of
`block:`. Putting `loop:` on a `block` fails with
`'loop' is not a valid attribute for a Block`.

**First form: `include_tasks` and `loop_var`.** The outer task includes a task
file on each pass, and that file carries its own loop. Both loops would use
`item`: `loop_var` gives the loop of each level another name. Create
`fichiers-compte.yml` next to `lab.yml`:

```yaml
---
- name: Boucle interne sur les fichiers du compte courant
  ansible.builtin.debug:
    msg: "Compte {{ compte.nom }}, fichier {{ fichier }}"
  loop: "{{ compte.fichiers }}"
  loop_control:
    loop_var: fichier
```

Then replace the content of `lab.yml`:

```yaml
---
- name: Boucle imbriquee avec include_tasks
  hosts: db1.lab
  gather_facts: false
  vars:
    comptes:
      - { nom: nadia, fichiers: [.profile, .gitconfig, .vimrc] }
      - { nom: yann, fichiers: [.profile] }
  tasks:
    - name: Boucle externe sur les comptes
      ansible.builtin.include_tasks: fichiers-compte.yml
      loop: "{{ comptes }}"
      loop_control:
        loop_var: compte
        label: "{{ compte.nom }}"
```

Run. The file is included twice, once per account, and each inclusion shows its
own lines:

```text
ok: [db1.lab] => (item=.profile) => {
    "msg": "Compte nadia, fichier .profile"
}
ok: [db1.lab] => (item=.gitconfig) => {
    "msg": "Compte nadia, fichier .gitconfig"
}
ok: [db1.lab] => (item=.vimrc) => {
    "msg": "Compte nadia, fichier .vimrc"
}
...
ok: [db1.lab] => (item=.profile) => {
    "msg": "Compte yann, fichier .profile"
}
```

Without these `loop_var`, Ansible warns that both loops compete for the same
name:

```text
[WARNING]: The variable 'item' is already in use.
...
You should set the `loop_var` value in the `loop_control` option for the task to something else to avoid variable collisions and unexpected behavior.
```

**Second form: the `subelements` filter.** It produces a single list of
`[account, file]` pairs. In the loop, `item.0` is the account and `item.1` the
file.

**Your turn.** Replace the outer task with **a single**
`ansible.builtin.debug` task that shows the same messages with
`loop: "{{ comptes | subelements('fichiers') }}"`, and a label
`nadia/.profile`. Before running, count how many passes the loop will make.

<details>
<summary>Answer</summary>

Four passes: three files for `nadia`, one for `yann`.

```text
ok: [db1.lab] => (item=nadia/.profile) => {
    "msg": "Compte nadia, fichier .profile"
}
ok: [db1.lab] => (item=nadia/.gitconfig) => {
    "msg": "Compte nadia, fichier .gitconfig"
}
ok: [db1.lab] => (item=nadia/.vimrc) => {
    "msg": "Compte nadia, fichier .vimrc"
}
ok: [db1.lab] => (item=yann/.profile) => {
    "msg": "Compte yann, fichier .profile"
}
```

The message is written `"Compte {{ item.0.nom }}, fichier {{ item.1 }}"` and
the label `"{{ item.0.nom }}/{{ item.1 }}"`.

</details>

🔍 **Observation**: with `subelements`, a single loop is enough and `item` is
never ambiguous. `include_tasks` stays useful when the inner loop carries
several tasks.

## 📚 Exercise 8: the trap, `loop` rejects a string

`loop:` only accepts a **list**. A variable holding a single name is often
written as a plain string:

```yaml
---
- name: Boucler sur une chaîne
  hosts: db1.lab
  gather_facts: false
  vars:
    paquets: "abc"
  tasks:
    - name: Afficher chaque paquet
      ansible.builtin.debug:
        msg: "Paquet : {{ item }}"
      loop: "{{ paquets }}"
```

Run: the task fails, and the message says what `loop` received.

```text
[ERROR]: The `loop` value must resolve to a 'list', not 'str'.
Origin: $ANSIBLE_TRAINING/labs/ecrire-code/boucles-loop/lab.yml:11:13

 9       ansible.builtin.debug:
10         msg: "Paquet : {{ item }}"
11       loop: "{{ paquets }}"
               ^ column 13

Provide a list of items/templates, or a template resolving to a list.

fatal: [db1.lab]: FAILED! => {"msg": "The `loop` value must resolve to a 'list', not 'str'."}
```

**Your turn.** First fix the data: write `paquets: ["abc"]`. The loop makes one
pass.

If you do not control the variable, accept both forms in the loop:

```yaml
loop: "{{ [paquets] | flatten }}"
```

🔍 **Observation**: `[paquets]` puts the value in a list. If it was already a
list, `flatten` removes the extra level. Try with `"abc"`, then with
`["abc", "def"]`: one pass, then two.

## 🧹 Clean up the exercises

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/loop-*.txt"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_compta state=absent"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_stages state=absent"
```

The `atelier_ventes` group was already removed in exercise 3.

## 🔍 Observations to note

- **`loop:`** is the recommended form since Ansible 2.5. The `with_*` forms remain valid.
- **`loop_control: label:`** is **mandatory in practice** on loops over dicts.
- **`when:`** skips an element, it removes nothing: to remove, you need a `state: absent` task.
- **`selectattr`**, **`map`**, **`sort`** and **`join`** derive a summary from the list.
- **`dict2items`** converts a dict into a `[{key, value}]` list to loop over it.
- **`index_var:`** and **`pause:`** set the identification and pace of the iterations.
- **`subelements`** flattens a double loop into one; **`loop_var:`** tells apart the two levels of an `include_tasks` in a loop.
- **`loop:`** rejects a string or a dict: it needs a list.

## 🤔 Reflection questions

1. You want to create `/etc/myapp/conf.d/<name>.conf` files from a list of
   `{name, content}` dicts. How do you combine `loop:`, `template:` and
   `loop_control:`?

   <details>
   <summary>Answer</summary>

   A single `ansible.builtin.template` task with `loop:` over the list. The
   `dest:` uses the field of the pass: `/etc/myapp/conf.d/{{ item.name }}.conf`.
   The Jinja2 template reads `item.content`.
   `loop_control: label: "{{ item.name }}"` avoids printing the whole content on
   each pass.

   </details>

2. A colleague writes `paquets: nginx` instead of `paquets: [nginx]`. Do you
   prefer fixing the data, or accepting both forms in the loop? Why?

   <details>
   <summary>Answer</summary>

   If you own the data, fix it: a list stays a list, and the error of exercise 8
   flags it right away. If the variable comes from elsewhere (an inventory kept
   by another team, a `-e` on the command line), accept both forms with
   `[paquets] | flatten`.

   </details>

3. You loop over 100 packages with `package:` and `loop:`. It is slow. Why is
   `package: name: [...]` (without a loop) much faster?

   <details>
   <summary>Answer</summary>

   With `loop:`, the module runs once per package: 100 round trips to the
   machine and 100 runs of the package manager. With a list in `name:`, the
   module runs once and the package manager installs everything in a single
   transaction.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`loop_control: extended: true`**: exposes `ansible_loop` with `index`,
  `index0`, `first`, `last`, `length`, `revindex`, `previtem`, `nextitem`. Very
  handy in a Jinja2 template, for example to put no comma after the last
  element.
- **`until:` + `retries:` + `delay:`**: replays a task until a condition is
  true. Different from `loop:`, which iterates over data.
- **Merging lists**: `loop: "{{ [list1, list2] | flatten }}"` walks several
  lists in a single loop.
- **`subelements`**: loop over the **sub-elements** of a list of dicts, like an
  SQL join. The lab "Legacy with_* loops: migrating to loop" shows the
  migration from `with_subelements`.

## 🔍 Lint with `ansible-lint`

Before running pytest, check the quality of your `lab.yml` and of your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/boucles-loop/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml

# Production profile, the strictest
ansible-lint --profile production labs/ecrire-code/boucles-loop/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows good practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: add `ansible-lint --profile production` to a pre-commit hook
> to block any commit that would introduce anti-patterns.
