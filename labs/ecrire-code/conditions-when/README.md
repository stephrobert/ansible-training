# Lab 20 — `when:` conditions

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

🔗 [**Ansible conditions: when, operators, multi-conditions**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/conditions-when/) (in French)

`when:` filters the execution of a task with a **Jinja2 expression that returns
a boolean**. Without a condition, the task runs on every targeted host. With
`when:`, it only runs where the expression is `true`. You use it for a fleet
that mixes distributions, for an option enabled on request, or to skip a task
that is already done. The expression is written **without `{{ }}`**: `when:` is
already a Jinja2 expression.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Condition** a task on a fact (`ansible_facts['os_family']`, OS version).
2. **Combine** several conditions with `and`, `or` and parentheses.
3. **Test** whether a variable is defined (`is defined`, `is not defined`).
4. **Test** the type of a value (`is string`, `is mapping`, `is sequence`).
5. **Fix** a `when:` that fails because it receives text instead of a boolean.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible all -m ping
ansible webservers:dbservers -b -m ansible.builtin.shell -a "rm -f /tmp/when-*.txt"
```

`webservers:dbservers` targets both groups at once: web1, web2 and db1.

## 📚 Exercise 1 — A simple condition on a fact

Create `labs/ecrire-code/conditions-when/lab.yml`:

```yaml
---
- name: Demo when sur fact OS
  hosts: webservers:dbservers
  become: true
  gather_facts: true
  tasks:
    - name: Tache famille RedHat uniquement
      ansible.builtin.copy:
        content: "Famille redhat\n"
        dest: /tmp/when-redhat.txt
        mode: "0644"
      when: ansible_facts['os_family'] == "RedHat"

    - name: Tache famille Debian uniquement
      ansible.builtin.copy:
        content: "Famille debian\n"
        dest: /tmp/when-debian.txt
        mode: "0644"
      when: ansible_facts['os_family'] == "Debian"
```

**Run**:

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml
```

🔍 **Observation**: the three machines run AlmaLinux 9, of the RedHat family.
The first task shows `changed` on each of them, the second shows `skipping`. A
skipped task is not an error: the play goes on. On a Debian host, it would be
the other way round.

Facts are only available with `gather_facts: true`: with `false`, the variable
`ansible_facts['os_family']` does not exist and the task fails.

**No `{{ }}` in `when:`**:

```yaml
when: ansible_facts['os_family'] == "RedHat"            # ✅
when: "{{ ansible_facts['os_family'] == 'RedHat' }}"    # ❌ extra braces
```

## 📚 Exercise 2 — Combining with `and`, `or`

**Your turn**: at the end of the `tasks:` list of `lab.yml`, add an
`ansible.builtin.copy` task that writes `/tmp/when-and.txt`, only when **both**
conditions are true:

- the distribution (`ansible_facts['distribution']`) is `AlmaLinux`;
- the major version (`ansible_facts['distribution_major_version']`) is at
  least 9.

Write the two conditions as a list under `when:`. The major version is text
(`"9"`): convert it with `| int` before comparing it to a number.

Then add this task, which uses `or`:

```yaml
    - name: RHEL ou AlmaLinux
      ansible.builtin.copy:
        content: "RHEL ou AlmaLinux\n"
        dest: /tmp/when-or.txt
        mode: "0644"
      when: ansible_facts['distribution'] == "RedHat" or ansible_facts['distribution'] == "AlmaLinux"
```

Run the playbook again.

🔍 **Observation**: `/tmp/when-and.txt` and `/tmp/when-or.txt` are created on
the three machines. A **list under `when:`** means `and` between its items. For
an `or`, you write the operator in the expression.

When you mix both, parentheses set the order:

```yaml
when: (ansible_facts['os_family'] == "RedHat" and ansible_facts['distribution_major_version'] | int >= 9) or
      (ansible_facts['os_family'] == "Debian" and ansible_facts['distribution_major_version'] | int >= 12)
```

## 📚 Exercise 3 — Testing whether a variable is defined

Add these two tasks at the end of `tasks:`:

```yaml
    - name: Tache si optional_var defini
      ansible.builtin.copy:
        content: "Variable optional_var = {{ optional_var }}\n"
        dest: /tmp/when-defined.txt
        mode: "0644"
      when: optional_var is defined

    - name: Tache si optional_var absent
      ansible.builtin.copy:
        content: "optional_var n est pas defini\n"
        dest: /tmp/when-undefined.txt
        mode: "0644"
      when: optional_var is not defined
```

**First run it without the variable**:

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml
```

🔍 **Observation**: only the second task runs. `/tmp/when-undefined.txt` is
created, the `/tmp/when-defined.txt` task shows `skipping`.

**Run it again with the variable**:

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml \
  --extra-vars "optional_var=hello"
```

🔍 **Observation**: the other way round, `/tmp/when-defined.txt` is created.

## 📚 Exercise 4 — Testing the type of a value

Add this block at the end of `tasks:`:

```yaml
    - name: Tester le type de variable
      vars:
        config_dict: {host: db1, port: 5432}
        config_list: [a, b, c]
        config_string: "hello"
      block:
        - name: Le dictionnaire passe-t-il is sequence ?
          ansible.builtin.debug:
            msg: "config_dict is sequence = {{ config_dict is sequence }}"

        - name: Le texte passe-t-il is sequence ?
          ansible.builtin.debug:
            msg: "config_string is sequence = {{ config_string is sequence }}"
```

Run the playbook again.

🔍 **Observation**: both messages show `True`. `is sequence` accepts a list,
but **also a string and a dictionary**. `is string` and `is mapping` are more
precise.

**Your turn**: in the same `block:`, add a `debug` task that prints
`config_list est une liste`, with a `when:` that accepts **only** lists. Combine
`is sequence` with `is not string` and `is not mapping`. Check that if you
replace `config_list` with `config_dict` in the condition, the task is skipped.

The same test lets a variable hold either a single name or a list of names:

```yaml
loop: "{{ [packages] if packages is string else packages }}"
```

With `packages: nginx`, the loop runs once on `nginx`. With
`packages: [nginx, redis]`, it runs twice.

## 📚 Exercise 5 — Conditioning a loop

Add this task at the end of `tasks:`:

```yaml
    - name: Services actives seulement
      ansible.builtin.debug:
        msg: "Service {{ item.name }} sur port {{ item.port }}"
      loop:
        - { name: nginx, port: 80, enabled: true }
        - { name: redis, port: 6379, enabled: false }
        - { name: postgresql, port: 5432, enabled: true }
      when: item.enabled
```

Run the playbook again.

🔍 **Observation**: in a loop, `when:` is evaluated **for each item**. nginx and
postgresql are printed, redis shows `skipping`. A condition on the item and a
condition on a fact combine easily:

```yaml
      when:
        - item.enabled
        - ansible_facts['os_family'] == "RedHat"
```

## 📚 Exercise 6 — The trap: text instead of a boolean

Create `labs/ecrire-code/conditions-when/piege.yml`:

```yaml
---
- name: Le piege du texte dans when
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Tache conditionnee par app_enabled
      ansible.builtin.debug:
        msg: "app_enabled vaut {{ app_enabled }}"
      when: app_enabled
```

**Run it with `false` on the command line**:

```bash
ansible-playbook labs/ecrire-code/conditions-when/piege.yml -e app_enabled=false
```

🔍 **Observation**: the task fails with this message:

```text
Conditional result (True) was derived from value of type 'str' at "<CLI option '-e'>". Conditionals must have a boolean result.
```

Written as `key=value`, a variable passed with `-e` **always arrives as text**,
here `"false"`. A condition must return a real boolean: Ansible refuses the
text and stops the task.

**Your turn**: fix the condition with the `bool` filter, then run it twice, with
`-e app_enabled=false` and then with `-e app_enabled=yes`. The first time the
task is skipped, the second time it prints its message. `| bool` turns
`"true"`, `"yes"` and `"1"` into true, `"false"`, `"no"` and `"0"` into false.

The other fix passes a real boolean as JSON, without touching the condition:

```bash
ansible-playbook labs/ecrire-code/conditions-when/piege.yml -e '{"app_enabled": false}'
```

Finally, run it without any `-e`: the task fails on `'app_enabled' is
undefined`. For a variable that may be missing, first test
`app_enabled is defined`, or give it a default value with
`app_enabled | default(false) | bool`.

## 🔍 Observations to note

- **`when:`** = Jinja2 expression **without `{{ }}`**, which must return a boolean.
- **List under `when:`** = `and` between the items.
- **`is defined` / `is not defined`** = test whether a variable exists.
- **`is string` / `is mapping`** = test the type; **`is sequence`** also
  accepts a string and a dictionary.
- **`when: var | bool`** = turn the text received from `-e` into a boolean.
- **`when:` in a `loop:`** = filter per item, not per task.

## 🤔 Reflection questions

1. You have a playbook that must run on **RHEL 9+** **OR** **Debian 12+**.
   How do you write the `when:` (combination of `and` / `or` / parentheses)?

2. `when: my_dict.field is defined` returns **true** even when `my_dict.field`
   is `null`. What is the difference between "defined" and "not null"?

3. Why does `--extra-vars "app_enabled=false"` make a task conditioned by
   `when: app_enabled` **fail**? What are the two fixes?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`when:` on a block**: applies the condition to every task of the block,
  instead of repeating it on each one.
- **`failed_when:` + `when:`**: combine them to build audit logic (ex: fail if
  a mandatory file is missing, and only on RHEL 9+).
- **`is search` / `is match`**: test a regular expression against a string.
  `is search` looks anywhere, `is match` only at the start.
  `when: ansible_facts['kernel'] is search('el9')`.
- **`vars_prompt:` + `when:` pattern**: condition on an interactive answer
  (rare, useful for one-shot plays).

## 🔍 Linting with `ansible-lint`

Before running pytest, check the quality of your playbooks with
**`ansible-lint`**:

```bash
# Lint your lab files (guided tutorial)
ansible-lint labs/ecrire-code/conditions-when/lab.yml labs/ecrire-code/conditions-when/piege.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/conditions-when/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/conditions-when/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

Remove the files created by the course:

```bash
ansible webservers:dbservers -b -m ansible.builtin.shell -a "rm -f /tmp/when-*.txt"
```
