# Collection types: lists, dicts and nested structures

> 💡 **Landing here without doing the previous labs?**
> Each lab in this repository stands on its own. The lab VMs must answer the
> Ansible ping. From the root of the repository:
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Five `pong` are expected: `localhost` and the four VMs. Otherwise, run at
> the root of the repository:
>
> ```bash
> mise install
> mise run provision
> ```
>
> The details are in the [root README](../../../README.md#-démarrage-rapide).

## 🧠 Recap

🔗 [**Ansible collection types: list, dict, nested**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/types-collections/) (in French)

Beyond strings, numbers and booleans, Ansible handles two structures: the
**list** (`[git, curl]`) and the **dict** (`{host: db1.lab, port: 5432}`).
They nest: a list of dicts describes a set of accounts or services, a dict can
hold a list. You reach a field with dot notation (`account.name`) or with
brackets (`account['name']`), you filter with `selectattr`, you extract one
field with `map`, and you write them into a file with a `{% for %}` loop.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Declare** a list, a dict and a list of dicts in YAML.
2. **Reach** a nested field (`comptes[0].groupes[1]`).
3. **Choose** between dot notation and brackets.
4. **Filter** a list of dicts with `selectattr` and extract a field with
   `map`.
5. **Write** a file from a list with a `{% for %}` loop in `content:`.
6. **Diagnose** an access at the wrong nesting level.

## 🔧 Preparation

Every exercise targets **db1.lab**. Go to the root of the repository and check
that the machine answers:

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
```

The playbooks below keep French variable names (`comptes` for accounts,
`groupes` for groups, `nom` for name): they are the ones the outputs show.

## 📚 Exercise 1: a list and a dict

Create `labs/ecrire-code/types-collections/lab.yml`:

```yaml
---
- name: Découvrir les collections
  hosts: db1.lab
  gather_facts: false
  vars:
    paquets:
      - git
      - curl
      - tree
    base:
      host: db1.lab
      port: 5432
      nom: inventaire
  tasks:
    - name: Afficher chaque paquet
      ansible.builtin.debug:
        msg: "Paquet : {{ item }}"
      loop: "{{ paquets }}"

    - name: Afficher la connexion à la base
      ansible.builtin.debug:
        msg: "{{ base.host }}:{{ base.port }}/{{ base.nom }}"
```

**Before running it**, predict: how many `Paquet :` lines does the first task
print, and what text does the second one print?

```bash
ansible-playbook labs/ecrire-code/types-collections/lab.yml
```

<details><summary>Answer</summary>

```text
TASK [Afficher chaque paquet] **************************************************
ok: [db1.lab] => (item=git) => {
    "msg": "Paquet : git"
}
ok: [db1.lab] => (item=curl) => {
    "msg": "Paquet : curl"
}
ok: [db1.lab] => (item=tree) => {
    "msg": "Paquet : tree"
}

TASK [Afficher la connexion à la base] *****************************************
ok: [db1.lab] => {
    "msg": "db1.lab:5432/inventaire"
}
```

Three iterations: `loop:` walks the list, and `item` is a string on each turn.
The dict is not walked here: you read its keys one by one, `base.host`,
`base.port`, `base.nom`.

</details>

## 📚 Exercise 2: a list of dicts

Each element of a list can be a dict, with its own fields, one of them a list.
Replace the content of `lab.yml`:

```yaml
---
- name: Découvrir les collections
  hosts: db1.lab
  gather_facts: false
  vars:
    comptes:
      - nom: lea
        shell: /bin/bash
        groupes: [dev, docker]
      - nom: omar
        shell: /bin/sh
        groupes: [ops]
      - nom: ines
        shell: /bin/bash
        groupes: [ops, backup]
  tasks:
    - name: Afficher le shell de chaque compte
      ansible.builtin.debug:
        msg: "{{ item.nom }} utilise {{ item.shell }}"
      loop: "{{ comptes }}"
```

**Run** the playbook. Each line shows the whole dict as its header:

```text
ok: [db1.lab] => (item={'nom': 'lea', 'shell': '/bin/bash', 'groupes': ['dev', 'docker']}) => {
    "msg": "lea utilise /bin/bash"
}
```

Add a `loop_control:` to the task with `label: "{{ item.nom }}"`, at the same
level as `loop:`, and run it again. The header becomes `(item=lea)`.

Then add a `debug` task that prints **the second group of the first
account**. Lists count from 0.

<details><summary>Answer</summary>

```yaml
    - name: Deuxième groupe du premier compte
      ansible.builtin.debug:
        msg: "{{ comptes[0].groupes[1] }}"
```

```text
TASK [Deuxième groupe du premier compte] ***************************************
ok: [db1.lab] => {
    "msg": "docker"
}
```

`comptes[0]` is the dict of `lea`, `.groupes` its list, `[1]` the second
element of that list.

</details>

## 📚 Exercise 3: a key that contains a dash

Replace the content of `lab.yml`:

```yaml
---
- name: Lire une clé avec un tiret
  hosts: db1.lab
  gather_facts: false
  vars:
    limites:
      max-conn: 100
      timeout: 30
  tasks:
    - name: Afficher le timeout
      ansible.builtin.debug:
        msg: "timeout = {{ limites.timeout }}"

    - name: Afficher max-conn
      ansible.builtin.debug:
        msg: "max-conn = {{ limites.max-conn }}"
```

**Run** the playbook. The first task prints `timeout = 30`, the second one
fails:

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'max'
```

Jinja2 read `limites.max-conn` as `limites.max` minus `conn`. The `max` key
does not exist. Fix the second task so that it prints `max-conn = 100`.

<details><summary>Answer</summary>

```yaml
        msg: "max-conn = {{ limites['max-conn'] }}"
```

Bracket notation takes the key name as a string: a dash, a space or a leading
digit cause no trouble. It also accepts a variable, `limites[key_name]`, when
the key is only known at run time. Dot notation stays the most readable for a
simple key.

</details>

## 📚 Exercise 4: filter a list of dicts

Put the `comptes` list from exercise 2 back in `lab.yml`, and replace the
tasks with this one:

```yaml
    - name: Noms des comptes du groupe ops
      ansible.builtin.debug:
        msg: "{{ comptes | selectattr('groupes', 'contains', 'ops') | map(attribute='nom') }}"
```

`selectattr('groupes', 'contains', 'ops')` keeps the dicts whose `groupes`
field contains `ops`. `map(attribute='nom')` keeps only the `nom` field of
each one.

**Before running it**, predict the list it prints.

<details><summary>Answer</summary>

```text
TASK [Noms des comptes du groupe ops] ******************************************
ok: [db1.lab] => {
    "msg": [
        "omar",
        "ines"
    ]
}
```

</details>

Now add a task that prints **the names of the accounts whose shell is
`/bin/bash`**. The Jinja2 test that compares a field to a value is called
`equalto`. Run the task without `map` first, to see what `selectattr` keeps,
then add `map`.

<details><summary>Answer</summary>

```yaml
    - name: Noms des comptes en bash
      ansible.builtin.debug:
        msg: "{{ comptes | selectattr('shell', 'equalto', '/bin/bash') | map(attribute='nom') }}"
```

Without `map`, the task prints the two full dicts of `lea` and `ines`. With
`map`, only their names remain:

```text
ok: [db1.lab] => {
    "msg": [
        "lea",
        "ines"
    ]
}
```

</details>

## 📚 Exercise 5: write a file with `{% for %}`

A Jinja2 loop in the `content:` of a `copy` task writes one line per element.
Replace the content of `lab.yml` with a play that keeps the `comptes` list,
adds `become: true` at play level, and holds this task:

```yaml
    - name: Écrire la liste des comptes
      ansible.builtin.copy:
        dest: /tmp/tc-comptes.txt
        mode: "0644"
        content: |
          {% for c in comptes %}
          {{ c.nom }}={{ c.shell }}
          {% endfor %}
```

`{% ... %}` runs a statement, here the loop. `{{ ... }}` prints a value.
With `become: true`, the file belongs to root, like the challenge one. In
`/tmp`, only its owner or root can delete it: that is why the cleanup uses
`-b`.

**Before running it**, predict how many lines `/tmp/tc-comptes.txt` will hold.
Run the playbook, then read the file:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/tc-comptes.txt"
```

<details><summary>Answer</summary>

```text
db1.lab | CHANGED | rc=0 >>
lea=/bin/bash
omar=/bin/sh
ines=/bin/bash
```

Three lines, no blank line. The `{% for %}` and `{% endfor %}` lines write
nothing: Ansible removes the line break that follows a Jinja2 statement.

</details>

Run the playbook again. The task shows `ok` and the `PLAY RECAP` shows
`changed=0`: the file already has the requested content, `copy` does not
rewrite it.

## 📚 Exercise 6: the wrong-level trap

Create a second playbook, `labs/ecrire-code/types-collections/piege.yml`:

```yaml
---
- name: Le piège du mauvais niveau
  hosts: db1.lab
  gather_facts: false
  vars:
    sites:
      - nom: boutique
        port: 443
        tls:
          actif: true
          certificat: /etc/pki/tls/certs/boutique.crt
  tasks:
    - name: Afficher le certificat
      ansible.builtin.debug:
        msg: "{{ sites[0].certificat }}"
```

```bash
ansible-playbook labs/ecrire-code/types-collections/piege.yml
```

The task fails:

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'certificat'
```

The message says the dict it read has no `certificat` key. To see what it
really holds, add **before** the failing task a `debug` task with
`var: sites[0]` instead of `msg:`, and run it again.

<details><summary>Answer</summary>

```text
TASK [Afficher la structure du premier site] ***********************************
ok: [db1.lab] => {
    "sites[0]": {
        "nom": "boutique",
        "port": 443,
        "tls": {
            "actif": true,
            "certificat": "/etc/pki/tls/certs/boutique.crt"
        }
    }
}
```

`certificat` sits under `tls`. The right access is
`{{ sites[0].tls.certificat }}`, which prints
`/etc/pki/tls/certs/boutique.crt`.

</details>

## 🧹 Cleanup

Remove the file exercise 5 left on db1.lab:

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/tc-comptes.txt state=absent"
```

Then delete your two practice playbooks:

```bash
rm labs/ecrire-code/types-collections/lab.yml labs/ecrire-code/types-collections/piege.yml
```

## 🔍 Things to note

- A **list of dicts** describes a fleet: accounts, services, packages.
- `loop_control: label:` keeps the output readable when `item` is a dict.
- Dot notation by default, **brackets** for a key with a dash or a key held
  in a variable.
- `selectattr` keeps elements, `map(attribute=...)` extracts one field.
- `debug: var:` shows the real structure before you write a nested access.

## 🤔 Questions to think about

1. A list of 200 services carries a `tags` field. You want those whose `tags`
   contains both `backend` and `production`. How do you write that filter?

   <details><summary>Answer</summary>

   By chaining two `selectattr`: the second one filters what the first one
   kept.
   `services | selectattr('tags', 'contains', 'backend') | selectattr('tags', 'contains', 'production')`.

   </details>

2. How do you read `reglages.port` without an error when the `port` key may be
   missing?

   <details><summary>Answer</summary>

   With the `default` filter: `{{ reglages.port | default(8080) }}` prints
   `8080` when the key is missing. Without it, the task fails with
   `object of type 'dict' has no attribute 'port'`, as in exercise 6.

   </details>

3. To describe 50 users and their rights, would you pick a dict of dicts
   (`users: {alice: {...}, bob: {...}}`) or a list of dicts
   (`users: [{name: alice, ...}, {name: bob, ...}]`)?

   <details><summary>Answer</summary>

   A list of dicts is walked directly with `loop:`, filtered with
   `selectattr`, and keeps the written order. A dict of dicts gives direct
   access by name (`users.alice`) and forbids duplicates, but you need
   `dict2items` to loop over it. Pick the list when you process the whole
   fleet, the dict when you often look up one element by its key.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`combine`**: merge two dicts, for instance a base configuration and its
  per-environment overrides
  (`app_defaults | combine(app_overrides, recursive=True)`).
- **`dict2items`** and **`items2dict`**: turn a dict into a list of dicts to
  loop over it, and back.
- **`json_query`**: extract data from a large JSON document, such as the
  response of the `uri` module. This filter comes from the
  `community.general` collection.

## 🔍 Lint with `ansible-lint`

Before running `dsoxlab check`, run the linter on your solution:

```bash
ansible-lint labs/ecrire-code/types-collections/challenge/solution.yml
```

The `.ansible-lint` file at the root of the repository enforces the
`production` profile. Among other things, the linter checks full module names
(FQCN), a `name:` on every task and file modes written as strings.
