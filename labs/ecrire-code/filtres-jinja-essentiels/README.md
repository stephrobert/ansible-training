# Lab 19 — Essential Jinja2 filters (`default`, `combine`, `selectattr`, `map`)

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

🔗 [**Essential Jinja2 filters in Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/filtres-jinja-essentiels/) (in French)

Jinja2 filters transform a value via the **`{{ value | filter }}`** syntax.
Ansible provides the standard Jinja2 filters and adds its own. The ones in the
table cover most daily use:

| Category | Filters |
|---|---|
| Security | `default`, `mandatory` |
| Strings | `upper`, `lower`, `title`, `regex_replace`, `replace`, `trim` |
| Lists | `unique`, `union`, `difference`, `intersect`, `length`, `sort` |
| Dicts | `dict2items`, `items2dict`, `combine` |
| Filtering | `selectattr`, `rejectattr`, `map`, `select`, `reject` |
| Serialization | `to_json`, `to_yaml`, `to_nice_yaml`, `from_json`, `from_yaml` |

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Apply** `default()` to handle missing or empty variables.
2. **Manipulate** lists (unique, union, difference, sort).
3. **Filter** a list of dicts with `selectattr` + `map(attribute=...)`.
4. **Merge** two dicts with `combine` (with or without `recursive`).
5. **Serialize** a variable to JSON/YAML for debug or export.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
```

## 📚 Exercise 1 — `default()` (handling absence)

Create `labs/ecrire-code/filtres-jinja-essentiels/lab.yml`:

```yaml
---
- name: Demo filtres essentiels
  hosts: db1.lab
  gather_facts: false
  vars:
    explicit_value: "defini"
    empty_value: ""
    # undefined_value n'est volontairement pas definie
  tasks:
    - name: default sur une variable absente
      ansible.builtin.debug:
        msg: "{{ undefined_value | default('absent') }}"

    - name: default sur une variable vide
      ansible.builtin.debug:
        msg: "{{ empty_value | default('absent') }}"

    - name: default sur une variable vide, avec true
      ansible.builtin.debug:
        msg: "{{ empty_value | default('absent', true) }}"

    - name: mandatory sur une variable absente
      ansible.builtin.debug:
        msg: "{{ undefined_value | mandatory }}"
      ignore_errors: true
```

**Run**:

```bash
ansible-playbook labs/ecrire-code/filtres-jinja-essentiels/lab.yml
```

🔍 **Observation**:

- `default('absent')` on a **missing** variable prints `absent`.
- `default('absent')` on an **empty** variable (`""`) prints an empty string:
  the variable exists, `default` does not replace it.
- `default('absent', true)` prints `absent`: with `true`, an empty value counts
  as missing.
- `mandatory` makes the task fail on `Mandatory variable 'undefined_value'
  not defined`. You use it at the start of a play to require a variable.
  `ignore_errors: true` lets the play go on for the rest of the lab.

## 📚 Exercise 2 — Filters on lists

Add this block at the end of `tasks:`:

```yaml
    - name: Demo listes
      vars:
        fruits: [pomme, banane, cerise, banane, fraise]
        legumes: [carotte, salade, banane]
      block:
        - name: unique
          ansible.builtin.debug:
            msg: "{{ fruits | unique }}"

        - name: union
          ansible.builtin.debug:
            msg: "{{ fruits | union(legumes) }}"

        - name: difference (fruits qui ne sont pas des legumes)
          ansible.builtin.debug:
            msg: "{{ fruits | difference(legumes) }}"

        - name: intersect (commun aux deux)
          ansible.builtin.debug:
            msg: "{{ fruits | intersect(legumes) }}"

        - name: length
          ansible.builtin.debug:
            msg: "Nombre : {{ fruits | length }}"
```

Run the playbook again.

🔍 **Observation**:

- `unique` returns `[pomme, banane, cerise, fraise]`: the second `banane` is gone.
- `union` returns the six items of both lists, without duplicates, but **in an
  order that may change from one run to the next**. Run it again to see it.
- `difference` returns `[pomme, cerise, fraise]`, `intersect` returns `[banane]`.
- `length` counts the items, duplicates included: `5`.

**Your turn**: change the `union` task so that it always returns the same
list, sorted alphabetically. Add the filter that sorts.

## 📚 Exercise 3 — Filters on lists of dicts (`selectattr` + `map`)

Add this block at the end of `tasks:`:

```yaml
    - name: Demo filtres listes de dicts
      vars:
        users:
          - { name: alice, role: admin, enabled: true }
          - { name: bob, role: user, enabled: true }
          - { name: charlie, role: admin, enabled: false }
          - { name: dave, role: user, enabled: true }
      block:
        - name: selectattr, admins seulement
          ansible.builtin.debug:
            msg: "{{ users | selectattr('role', 'equalto', 'admin') | list }}"

        - name: selectattr et map, noms des admins
          ansible.builtin.debug:
            msg: "{{ users | selectattr('role', 'equalto', 'admin') | map(attribute='name') | list }}"
```

Run the playbook again.

🔍 **Observation**: the first task returns the two dictionaries of alice and
charlie, the second only their names, `[alice, charlie]`. `selectattr` keeps
the items whose field passes the test, `map(attribute='name')` takes one field
from each. `rejectattr` does the opposite of `selectattr`.
`selectattr('enabled')`, without a second argument, keeps the items whose field
is true.

**Your turn**: add a task that prints the names of the **enabled** admins only.
Chain two `selectattr` before `map`. The expected result is `[alice]`.

## 📚 Exercise 4 — Filters on dicts (`combine`, `dict2items`)

Add this block at the end of `tasks:`:

```yaml
    - name: Demo filtres dicts
      vars:
        base_config:
          host: db1.lab
          port: 5432
          pool_size: 10
        overrides:
          port: 6432
          timeout: 30
      block:
        - name: combine, overrides gagne
          ansible.builtin.debug:
            msg: "{{ base_config | combine(overrides) }}"

        - name: dict2items, convertir en liste pour boucler
          ansible.builtin.debug:
            msg: "{{ base_config | dict2items }}"

        - name: items2dict, l inverse apres filtrage
          ansible.builtin.debug:
            msg: "{{ base_config | dict2items | rejectattr('key', 'equalto', 'pool_size') | items2dict }}"
```

Run the playbook again.

🔍 **Observation**: `combine` returns `{host: db1.lab, port: 6432, pool_size: 10,
timeout: 30}`: the value on the right wins for `port`, the other keys are
added. `dict2items` returns a list of `{key: ..., value: ...}`, and
`items2dict` rebuilds the dictionary, here without `pool_size`.

Now add this block, with nested dictionaries:

```yaml
    - name: combine sur des dicts imbriques
      vars:
        base:
          app:
            name: myapp
            config:
              host: localhost
              port: 80
        override:
          app:
            config:
              port: 8080
      block:
        - name: Sans recursive
          ansible.builtin.debug:
            msg: "{{ base | combine(override) }}"

        - name: Avec recursive
          ansible.builtin.debug:
            msg: "{{ base | combine(override, recursive=true) }}"
```

Run the playbook again.

🔍 **Observation**:

- Without `recursive`, the merge stops at the first level: the `app` key on the
  right **replaces** the one on the left **entirely**. The result is
  `{app: {config: {port: 8080}}}`: `app.name` and `app.config.host` are lost.
- With `recursive=true`, the merge goes down into the sub-dictionaries: you
  keep `name: myapp` and `host: localhost`, and only `port` becomes `8080`.

## 📚 Exercise 5 — Serialization (`to_json`, `to_nice_yaml`, `from_json`)

Add this block at the end of `tasks:`:

```yaml
    - name: Demo serialisation
      vars:
        config:
          app: myapp
          ports: [80, 443]
          env: prod
        json_string: '{"version": "1.0", "tags": ["v1", "stable"]}'
      block:
        - name: to_json (compact)
          ansible.builtin.debug:
            msg: "{{ config | to_json }}"

        - name: to_nice_yaml (lisible)
          ansible.builtin.debug:
            msg: "{{ config | to_nice_yaml }}"

        - name: from_json, lire un JSON
          ansible.builtin.debug:
            msg: "Version : {{ (json_string | from_json).version }}"
```

Run the playbook again.

🔍 **Observation**: `to_json` returns the dictionary on a single line,
`to_nice_yaml` returns it as indented YAML, as text. `from_json` does the
opposite: it turns JSON text into a structure, whose key you then read
(`Version : 1.0`). You use it to read the output of a `command:` that prints
JSON, or to write a configuration file.

## 📚 Exercise 6 — The trap: `default('')` instead of `default(omit)`

Add these two tasks at the end of `tasks:`:

```yaml
    - name: Owner vide
      become: true
      ansible.builtin.copy:
        content: "test\n"
        dest: /tmp/filtres-owner.txt
        owner: "{{ file_owner | default('') }}"
        mode: "0644"
      ignore_errors: true

    - name: Owner omis
      become: true
      ansible.builtin.copy:
        content: "test\n"
        dest: /tmp/filtres-omit.txt
        owner: "{{ file_owner | default(omit) }}"
        mode: "{{ file_mode | default('0644') }}"
```

Run the playbook again.

🔍 **Observation**:

- The first task fails on `chown failed: failed to look up user`: with
  `default('')`, the module receives `owner: ""` and looks for a user without a
  name.
- The second one succeeds. With `default(omit)`, Ansible acts as if the
  `owner:` parameter were **not written**: the module keeps its usual behaviour.
- `mode: "{{ file_mode | default('0644') }}"` gives `0644` when `file_mode` is
  missing.

**Your turn**: run it again with `-e file_owner=nobody`. The second task then
gives the file to `nobody`: check it with
`ansible db1.lab -m ansible.builtin.command -a "ls -l /tmp/filtres-omit.txt"`.

## 🔍 Observations to note

- **`default(value, true)`**: with `true`, an empty value counts as missing.
- **`mandatory`**: makes the task fail if the variable is missing.
- **`union`** does not keep the order: add `sort` for a stable result.
- **`selectattr` + `map(attribute=...)`** = the usual combination on a list of dicts.
- **`combine`** merges at the first level; **`recursive=true`** goes into the sub-dicts.
- **`default(omit)`** = do not pass the parameter, rather than passing it an empty string.
- **`to_nice_yaml`** = display a variable in a readable form.

## 🤔 Reflection questions

1. You want to extract the **emails** of the admin users from a list of dicts
   `users: [{name, role, email}]`. What filter pipeline?

2. You merge `defaults: {a: 1, b: 2}` with `overrides: {b: 99, c: 3}`. Without
   `recursive=True`, the result is `{a: 1, b: 99, c: 3}`. When does `recursive=True`
   change anything?

3. `lookup('file', 'config.json') | from_json` vs `lookup('file', 'config.yml') |
   from_yaml`: what is the difference with a simple `vars_files: - config.yml`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`json_query`**: Ansible's equivalent of `jq`, for complex extractions
  like `data.items[?status=='active'].id`. See lab 27 (advanced filters).
- **`regex_replace`**: substitution by regex, `{{ 'web1.lab' | regex_replace('\\..*$', '') }}` → `web1`.
- **`b64encode` / `b64decode`**: to prepare a secret to pass in an HTTP header
  or store in a Kubernetes manifest.
- **`ansible.utils.ipaddr`**: work with IP addresses and networks,
  `{{ '192.168.1.0/24' | ansible.utils.ipaddr('first_usable') }}` → `192.168.1.1`.
- **`var | trim` pattern**: eliminate accidental spaces / `\n`. EVERY capture
  of `register: r.stdout` should go through `| trim`.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/filtres-jinja-essentiels/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/filtres-jinja-essentiels/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/filtres-jinja-essentiels/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/filtres-owner.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/filtres-omit.txt state=absent"
```
