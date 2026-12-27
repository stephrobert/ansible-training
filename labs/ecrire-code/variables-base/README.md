# Variables: declaration and scope

> 💡 **Coming straight to this lab without doing the previous ones?**
> Each lab in this repository stands on its own. The lab VMs must answer the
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
> mise run provision
> ```
>
> Details are in the [root README](../../../README.md#installation).

## 🧠 Reminder

🔗 [**Ansible variables: declaration, scope and override with --extra-vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/variables-base/) (in French)

A variable is declared in the play (`vars:`), in a file loaded by the play
(`vars_files:`), in the inventory (`group_vars/`, `host_vars/`) or on the
command line (`--extra-vars`). When the same variable exists in several
places, Ansible keeps the one from the highest level: the play's `vars:` is
level 12, `vars_files:` level 14, `--extra-vars` level 22, the highest of all.

## 🎯 Objectives

By the end of this lab, you will be able to:

1. **Read** the error of a variable used outside its play.
2. **Load** a variables file with `vars_files:` and spot a wrong path.
3. **Override** a value with `--extra-vars`, as text or as JSON.
4. **Pass** a whole file of overrides with `--extra-vars "@file"`.
5. **Spot** a YAML value read as another type than intended.

## 🔧 Preparation

All exercises target **db1.lab** and write nothing on it: they display values
with `debug`. Go to the repository root, check that the machine answers, then
create the course working folder:

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/variables-base/essai/vars
```

## 📚 Exercise 1: a variable only exists in its play

Create `labs/ecrire-code/variables-base/essai/portee.yml`:

```yaml
---
- name: Premier play
  hosts: db1.lab
  gather_facts: false
  vars:
    wiki_nom: "wiki-equipe"
    wiki_port: 8090
  tasks:
    - name: Afficher le wiki
      ansible.builtin.debug:
        msg: "{{ wiki_nom }} écoute sur {{ wiki_port }}"

- name: Second play
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Relire le nom du wiki
      ansible.builtin.debug:
        msg: "{{ wiki_nom }}"
```

**Before running it**, predict what each of the two plays displays.

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/portee.yml
```

<details><summary>Answer</summary>

```text
TASK [Afficher le wiki] ********************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe écoute sur 8090"
}

TASK [Relire le nom du wiki] ***************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'wiki_nom' is undefined
```

The first play displays its two variables. The second fails on
`'wiki_nom' is undefined`: a play's `vars:` stop at the end of that play. To
share a value between several plays, put it in the inventory (`group_vars/`,
`host_vars/`) or in a file that each play loads.

</details>

## 📚 Exercise 2: load a file with `vars_files:`

Create the variables file
`labs/ecrire-code/variables-base/essai/vars/wiki.yml`:

```yaml
---
wiki_racine: /srv/wiki
wiki_workers: 4
```

Then create `labs/ecrire-code/variables-base/essai/fichier.yml`:

```yaml
---
- name: Charger un fichier de variables
  hosts: db1.lab
  gather_facts: false
  vars:
    wiki_nom: "wiki-equipe"
  tasks:
    - name: Afficher les réglages
      ansible.builtin.debug:
        msg: "{{ wiki_nom }} : racine {{ wiki_racine }}, {{ wiki_workers }} workers"

    - name: Type de wiki_workers
      ansible.builtin.debug:
        msg: "wiki_workers est de type {{ wiki_workers | type_debug }}"
```

This play does not load `vars/wiki.yml` yet. Add to the play, at the same
level as `vars:`, the block that loads it, then run:

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml
```

<details><summary>Answer</summary>

```yaml
  vars_files:
    - vars/wiki.yml
```

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 4 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

The `vars/wiki.yml` path starts from the playbook's folder, `essai/`, not from
the folder where you run the command. The `type_debug` filter gives the type
YAML read: `4` without quotes is an integer.

</details>

Now make a typo: replace `vars/wiki.yml` with `vars/wikis.yml` in the play.
**Before running it**, predict when Ansible will complain: when the play
loads, or later?

<details><summary>Answer</summary>

```text
TASK [Afficher les réglages] ***************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'wiki_racine' is undefined
```

Ansible does not report the missing file. The play starts, and the first task
that reads a variable from the file fails, on `'wiki_racine' is undefined`.
Faced with this message, check the `vars_files:` path first. Run again with
`-vvv`: when the file is read, the output contains a line
`Read `vars_file` '…/essai/vars/wiki.yml'`. With the wrong path, that line
does not appear.

</details>

Put `vars/wiki.yml` back in the play before going on.

## 📚 Exercise 3: override with `--extra-vars`

Run the playbook forcing the number of workers:

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars "wiki_workers=8"
```

**Before running it**, predict the two lines displayed: the value of
`wiki_workers`, and its type.

<details><summary>Answer</summary>

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 8 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type str"
}
```

The value `8` wins over the file's `4`: `--extra-vars` is level 22, above
`vars_files:` (14). But it arrives as text (`str`). Written as `key=value`, a
command-line variable is always a string, even when it looks like a number.

</details>

Run again passing the same value as JSON, so that it stays an integer. The
JSON goes between single quotes, because it contains double quotes:

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars '{"wiki_workers": 8}'
```

<details><summary>Answer</summary>

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 8 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

In JSON, `8` without quotes is a number. The type matters as soon as a task
compares or computes: a `wiki_workers > 4` comparison fails on a string.

</details>

## 📚 Exercise 4: a whole file of overrides

During an incident, you want to change several settings at once without
touching the playbook or `vars/wiki.yml`. Create
`labs/ecrire-code/variables-base/essai/vars/urgence.yml`:

```yaml
---
wiki_workers: 12
wiki_racine: /srv/wiki-secours
```

Run `essai/fichier.yml` passing this file to `--extra-vars`. A file name is
passed preceded by `@`. Write the command yourself.

<details><summary>Answer</summary>

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars "@labs/ecrire-code/variables-base/essai/vars/urgence.yml"
```

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki-secours, 12 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

Both values of the emergency file win, and `wiki_workers` stays an integer: a
YAML file keeps its types. The path after `@` starts from the folder where
you run the command, not from the playbook.

</details>

## 📚 Exercise 5: a value read as the wrong type

Add two lines at the end of `essai/vars/wiki.yml`:

```yaml
wiki_id: 0042
wiki_public: yes
```

Add to `essai/fichier.yml` a `debug` task that displays the value and type of
`wiki_id`, then another one for `wiki_public`, following the « Type de
wiki_workers » task. **Before running it**, predict what you will read.

<details><summary>Answer</summary>

```yaml
    - name: Valeur et type de wiki_id
      ansible.builtin.debug:
        msg: "wiki_id = {{ wiki_id }} ({{ wiki_id | type_debug }})"

    - name: Valeur et type de wiki_public
      ansible.builtin.debug:
        msg: "wiki_public = {{ wiki_public }} ({{ wiki_public | type_debug }})"
```

```text
TASK [Valeur et type de wiki_id] ***********************************************
ok: [db1.lab] => {
    "msg": "wiki_id = 34 (int)"
}

TASK [Valeur et type de wiki_public] *******************************************
ok: [db1.lab] => {
    "msg": "wiki_public = True (bool)"
}
```

Ansible reads YAML according to version 1.1 of the standard. A number that
starts with `0` is read as octal there: `0042` becomes the integer 34, not 42.
The word `yes` is a boolean there, like `no`, `on` and `off`.

</details>

Fix the file to get the string `0042` and the string `yes`, then run again.

<details><summary>Answer</summary>

```yaml
wiki_id: "0042"
wiki_public: "yes"
```

```text
TASK [Valeur et type de wiki_id] ***********************************************
ok: [db1.lab] => {
    "msg": "wiki_id = 0042 (str)"
}

TASK [Valeur et type de wiki_public] *******************************************
ok: [db1.lab] => {
    "msg": "wiki_public = yes (str)"
}
```

Quotes force a string. For a real boolean, write `true` or `false`, which
leave no doubt.

</details>

## 🧹 Cleanup

The exercises wrote nothing on db1.lab. Delete the course working folder:

```bash
rm -r labs/ecrire-code/variables-base/essai
```

## 🔍 Notes

- A play's `vars:` stop at the end of the play.
- A `vars_files:` path starts from the playbook's folder. A missing file
  raises no error: only the task that reads the variable fails.
- `--extra-vars "key=value"` always gives text. JSON and an `@…` file keep
  the types.
- `0042` without quotes is 34, `yes` is `True`. `type_debug` shows the type
  actually read.

## 🤔 Questions

1. An operator must force `wiki_workers` to 16 during an incident, without
   changing the repository. Which command do you give them, and why this
   choice rather than editing `vars/wiki.yml`?

   <details><summary>Answer</summary>

   `--extra-vars '{"wiki_workers": 16}'`, or a file passed with `@`. The
   command line is level 22: nothing can contradict it, and the repository
   stays as it is. Editing `vars/wiki.yml` for one run means risking to
   forget to revert it.

   </details>

2. `wiki_racine` is defined both in the play's `vars:` and in
   `vars/wiki.yml`. Which of the two values applies?

   <details><summary>Answer</summary>

   The one from `vars/wiki.yml`: `vars_files:` (level 14) is above the play's
   `vars:` (level 12), even though `vars:` is written in the play. The
   `precedence-variables` lab measures this case in detail.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`include_vars:`**: a task that loads a variables file during the run, for
  example depending on the detected distribution. It is level 18, above
  `vars_files:`.
- **`set_fact:`**: a task that creates or changes a variable for the current
  host, during the play. It is level 19.

## 🔍 Lint with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/variables-base/challenge/solution.yml
```

The `.ansible-lint` file at the repository root enforces the `production`
profile. The linter checks in particular full module names (FQCN), a `name:`
on every task and file modes written as strings.
