# Lab 28 — Jinja2 tests (`is defined`, `is mapping`, `is sequence`, `is match`)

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

🔗 [**Ansible Jinja2 tests**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/tests-jinja/) (in French)

**Jinja2 tests** are written with **`is`** and return a boolean:
`{{ var is defined }}`, `{{ var is mapping }}`, `{{ host is match('web') }}`. A
**filter** transforms a value, a test **asks a question** about it.

The most useful tests:

| Test | True if... |
|---|---|
| `is defined` / `is undefined` | the variable exists / does not exist |
| `is none` | the variable exists but is `null` |
| `is string` | it is a string |
| `is mapping` | it is a dictionary |
| `is sequence` | it is a list, **but also a string or a dictionary** |
| `is iterable` | a loop can walk through it, strings and dictionaries included |
| `is number` / `is integer` / `is float` | it is a number |
| `is match` | the string **starts** with the pattern |
| `is search` / `is regex` | the pattern appears **anywhere** in the string |
| `is in [list]` | the value is in the list |
| `is divisibleby(n)` | divisible by `n` |
| `is even` / `is odd` | even / odd |

A test is negated with `not`: `{{ var is not defined }}`.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Test** whether a variable exists (`is defined`, `is undefined`, `is none`).
2. **Check** the type (`is string`, `is mapping`, `is sequence`).
3. **Test** a pattern with `is match` (start of the string) and `is search` (anywhere).
4. **Test** membership in a list (`is in`).
5. **Combine** tests in a `when:`, an `assert` and a template.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
```

## 📚 Exercise 1 — `is defined`, `is undefined`, `is none`

Create `labs/ecrire-code/tests-jinja/lab.yml`. The variables declared here are
used by every exercise:

```yaml
---
- name: Demo tests jinja2
  hosts: db1.lab
  gather_facts: false
  vars:
    explicit_var: "hello"
    null_var: null
    # implicit_var n'est volontairement pas definie
    config_dict: {host: db1, port: 5432}
    config_list: [a, b, c]
    config_string: "hello"
    config_int: 42
    hostname1: "web1.lab"
    hostname2: "db1.prod.example.com"
    log_line: "Connection from 192.168.1.42 on port 22"
    user_role: "admin"
    allowed_roles: [admin, manager, owner]
  tasks:
    - name: explicit_var is defined
      ansible.builtin.debug:
        msg: "{{ explicit_var is defined }}"

    - name: implicit_var is undefined
      ansible.builtin.debug:
        msg: "{{ implicit_var is undefined }}"

    - name: null_var existe meme si elle vaut null
      ansible.builtin.debug:
        msg: "defined : {{ null_var is defined }}, none : {{ null_var is none }}"
```

**Run**:

```bash
ansible-playbook labs/ecrire-code/tests-jinja/lab.yml
```

🔍 **Observation**: the first two tasks print `"msg": true`. The third prints
`defined : True, none : True`: `is defined` is true even when the variable is
`null`. To require a real value, combine both tests:

```yaml
when: my_var is defined and my_var is not none
```

## 📚 Exercise 2 — Type tests

Add these tasks at the end of `tasks:`:

```yaml
    - name: Le dictionnaire
      ansible.builtin.debug:
        msg: "mapping : {{ config_dict is mapping }}, sequence : {{ config_dict is sequence }}"

    - name: Le texte
      ansible.builtin.debug:
        msg: "string : {{ config_string is string }}, sequence : {{ config_string is sequence }}"

    - name: Le nombre
      ansible.builtin.debug:
        msg: "integer : {{ config_int is integer }}, number : {{ config_int is number }}"
```

Run the playbook again.

🔍 **Observation**: the dictionary and the string both answer
`sequence : True`. `is sequence` is therefore not enough to recognise a list.

**Your turn**: add a `debug` task that prints `config_list est une liste` with
a `when:` that accepts **only** lists: combine `is sequence`, `is not string`
and `is not mapping`. Then replace `config_list` with `config_dict`, then with
`config_string`, in the condition: the task must be skipped both times.

## 📚 Exercise 3 — Testing a pattern

Before running, write down whether you expect `True` or `False` for each line.
Then add the task at the end of `tasks:`:

```yaml
    - name: Tests de motif
      ansible.builtin.debug:
        msg:
          - "match web : {{ hostname1 is match('web') }}"
          - "match lab : {{ hostname1 is match('lab') }}"
          - "search lab : {{ hostname1 is search('lab') }}"
          - "search IP : {{ log_line is search('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"
          - "regex prod : {{ hostname2 is regex('\\.prod\\.') }}"
          - "match prod : {{ hostname2 is match('\\.prod\\.') }}"
```

Run the playbook again.

🔍 **Observation**: `match web`, `search lab`, `search IP` and `regex prod` are
`True`. `match lab` and `match prod` are `False`.

- **`is match`** only looks at the **start** of the string: `web1.lab` starts
  with `web`, not with `lab`. The pattern does not need to cover the whole
  string.
- **`is search`** and **`is regex`** look for the pattern **anywhere**.

To validate a **whole** value, surround the pattern with `^` and `$`:
`hostname1 is search('^web\\d+\\.lab$')`.

## 📚 Exercise 4 — `is in` (membership)

Add this task at the end of `tasks:`:

```yaml
    - name: Tester appartenance
      ansible.builtin.debug:
        msg: "{{ user_role is in allowed_roles }}"
```

Run it again: the task prints `"msg": true`.

**Your turn**: add a `debug` task that prints `Acces refuse`, and only when
`user_role` is **not** in `['readonly', 'guest']`. Use `is not in` in the
`when:`. Run it again with `-e user_role=guest`: the task must be skipped.

`is in` is a Jinja test, `in` the equivalent operator: `user_role in
allowed_roles` gives the same result.

## 📚 Exercise 5 — Combining tests in a `when:`

Add this block at the end of `tasks:`:

```yaml
    - name: Valider la config app
      vars:
        app_config: {host: db1.lab, port: 8080}
      block:
        - name: Tache conditionnee multi-tests
          ansible.builtin.debug:
            msg: "Validation OK"
          when:
            - app_config is defined
            - app_config is mapping
            - app_config.port is defined
            - app_config.port is integer
            - app_config.port > 1024
            - app_config.port < 65535

        - name: Valider avec assert
          ansible.builtin.assert:
            that:
              - app_config is defined
              - app_config.port is integer
              - app_config.port > 1024
            fail_msg: "app_config.port doit etre un entier > 1024"
            success_msg: "Config valide"
```

Run the playbook again.

🔍 **Observation**: the task prints `Validation OK` and the `assert` prints
`Config valide`. A **list** under `when:` means `and`: the task only runs when
every condition is true. Order matters: test existence **before** reading the
value.

**Your turn**: set `port` to `80` in `app_config` and run it again. The first
task is skipped, and the `assert` stops the play with its `fail_msg`. Set it
back to `8080`.

## 📚 Exercise 6 — Tests in a template

Create `labs/ecrire-code/tests-jinja/templates/conditional.j2`:

```jinja
{% if app_config is defined and app_config is mapping %}
[app]
{% if app_config.host is defined %}
host = {{ app_config.host }}
{% endif %}
{% if app_config.port is defined and app_config.port is integer %}
port = {{ app_config.port }}
{% endif %}
{% else %}
# Config app non definie
{% endif %}
```

Add these two tasks at the end of `tasks:`:

```yaml
    - name: Rendre le template avec app_config
      vars:
        app_config: {host: db1.lab, port: 8080}
      ansible.builtin.template:
        src: templates/conditional.j2
        dest: /tmp/tests-jinja-app.conf
        mode: "0644"

    - name: Rendre le template sans app_config
      ansible.builtin.template:
        src: templates/conditional.j2
        dest: /tmp/tests-jinja-vide.conf
        mode: "0644"
```

Run it again, then read both files:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/tests-jinja-app.conf /tmp/tests-jinja-vide.conf"
```

🔍 **Observation**: the first file holds the `[app]` section with
`host = db1.lab` and `port = 8080`. The second only holds
`# Config app non definie`. The template only produces a section when the
variables exist and have the right type, instead of failing on a missing
variable.

## 🔍 Observations to note

- **Jinja2 tests** = `var is test`, returns a boolean.
- **`is defined` / `is undefined`** = whether the variable exists.
- **`is none`** = the variable exists and is `null`.
- **`is string` / `is mapping`** = type tests; **`is sequence`** is also true
  for a string and a dictionary.
- **`is match`** looks at the start of the string, **`is search`** and
  **`is regex`** look anywhere.
- **`is in [list]`** = membership.
- **List under `when:`** = `and` between the items; `assert` to stop the play
  with a clear message.

## 🤔 Reflection questions

1. You want to test whether `app_config.tags` contains the tag `"production"`.
   Which test (or combination) do you use?

2. What is the difference between `var is none` and `var | length == 0` for an
   empty list?

3. Why is `is match('lab')` true for `lab.example.com` and false for
   `web1.lab`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **Custom tests**: you can write your own tests in Python in `test_plugins/`
  (rare, useful for business rules).
- **`type_debug`**: `{{ var | type_debug }}` prints the real type of a
  variable, handy when a type test surprises you.
- **`assert:` + tests**: validate the inputs at the start of a play, to fail
  early with a clear message.

## 🔍 Linting with `ansible-lint`

Before running pytest, check the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/tests-jinja/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/tests-jinja/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/tests-jinja/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/tests-jinja-app.conf state=absent"
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/tests-jinja-vide.conf state=absent"
```
