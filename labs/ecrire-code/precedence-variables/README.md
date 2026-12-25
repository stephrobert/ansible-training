# Variable precedence: the 22 levels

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

🔗 [**Ansible variable precedence (the 22 official levels)**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/precedence-variables/) (in French)

When the same variable is defined in several places, Ansible keeps the one
from the highest level. The full order is in the Ansible documentation,
[« Understanding variable precedence »](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence).
Here are the levels this lab handles, from weakest to strongest:

| Level | Source |
| --- | --- |
| 5 | `group_vars/all` next to the playbook |
| 7 | `group_vars/<group>` next to the playbook |
| 10 | `host_vars/<host>` next to the playbook |
| 12 | the play's `vars:` |
| 14 | the play's `vars_files:` |
| 18 | `include_vars` |
| 19 | `set_fact` and variables saved by `register` |
| 22 | `--extra-vars`, which wins over everything |

## 🎯 Objectives

By the end of this lab, you will be able to:

1. **Predict** the value kept between `group_vars/` and `host_vars/`.
2. **Read** with `ansible-inventory` the value the inventory gives a
   variable.
3. **Show** that the level wins over the order the tasks run in.
4. **Complete** a dict without replacing it, with the `combine` filter.
5. **Know** what `-vvv` tells about variables files, and what it does not.

## 🔧 Preparation

All exercises target **db1.lab**, a member of the `dbservers` group, and write
nothing on it: they display values with `debug`. Go to the repository root,
check that the machine answers, then create the course working folder:

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/precedence-variables/essai/group_vars
mkdir -p labs/ecrire-code/precedence-variables/essai/host_vars
mkdir -p labs/ecrire-code/precedence-variables/essai/vars
```

The `group_vars/` and `host_vars/` placed in `essai/` are read because they
sit next to the playbook. They do not touch the repository inventory.

## 📚 Exercise 1: group against host

Create `labs/ecrire-code/precedence-variables/essai/group_vars/all.yml`:

```yaml
---
origine: "group_vars/all"
```

Create in the same way `essai/group_vars/dbservers.yml`, with the value
`"group_vars/dbservers"`, and `essai/host_vars/db1.lab.yml`, with the value
`"host_vars/db1.lab"`. Finally create the playbook `essai/inventaire.yml`:

```yaml
---
- name: Qui gagne côté inventaire
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Afficher origine
      ansible.builtin.debug:
        var: origine
```

**Before running it**, predict the value displayed.

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/inventaire.yml
```

<details><summary>Answer</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "host_vars/db1.lab"
}
```

From the most general to the most precise: `all` (5), then the group (7),
then the host (10). The most precise value wins.

</details>

Delete `essai/host_vars/db1.lab.yml`, then run again. Which value is
displayed now?

<details><summary>Answer</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "group_vars/dbservers"
}
```

Without a host file, the `dbservers` group wins over `all`. Create
`essai/host_vars/db1.lab.yml` again before going on.

</details>

## 📚 Exercise 2: ask the inventory

`ansible-inventory` displays the variables the inventory gives a host,
without running a playbook. Its output is long: it also contains the
repository's common variables (`lab_domain`, `lab_timezone`…) and the cached
facts. Filter it with `grep`:

```bash
ansible-inventory --host db1.lab | grep origine
```

The command displays nothing: `ansible-inventory` only reads the repository
inventory, and your files sit next to the playbook. The `--playbook-dir`
option tells it where to find them:

```bash
ansible-inventory --host db1.lab \
  --playbook-dir labs/ecrire-code/precedence-variables/essai | grep origine
```

<details><summary>Answer</summary>

```text
    "origine": "host_vars/db1.lab"
```

The command gives the value the inventory keeps, `host_vars/db1.lab`. It
sees neither a play's `vars:`, nor `set_fact`, nor `--extra-vars`: for those,
you need a `debug` in the play.

</details>

## 📚 Exercise 3: the play against the inventory

Create `essai/play.yml`, a copy of `essai/inventaire.yml` to which you add a
`vars:` block giving `origine` the value `"vars du play"`. **Before running
it**, predict: the host file (10) or the play (12)?

<details><summary>Answer</summary>

```yaml
  vars:
    origine: "vars du play"
```

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "vars du play"
}
```

The whole inventory, host included, stays below level 12. A value written in
the play's `vars:` therefore hides every inventory value.

</details>

## 📚 Exercise 4: the level against the order

Create the file `essai/vars/tardif.yml`:

```yaml
---
origine: "include_vars"
```

Then the playbook `essai/ordre.yml`:

```yaml
---
- name: Le niveau contre l'ordre
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Poser origine par set_fact
      ansible.builtin.set_fact:
        origine: "set_fact"

    - name: Charger un fichier après coup
      ansible.builtin.include_vars:
        file: vars/tardif.yml

    - name: Afficher origine
      ansible.builtin.debug:
        var: origine
```

The file is loaded **after** the `set_fact`. **Before running it**, predict:
does the last value set win?

<details><summary>Answer</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "set_fact"
}
```

No. `set_fact` is level 19, `include_vars` level 18. The `include_vars` task
succeeds, but its value stays below. The order of the tasks does not decide,
the level does.

</details>

Run the same playbook again passing `origine=extra-vars` on the command line.
Write the command yourself.

<details><summary>Answer</summary>

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/ordre.yml \
  --extra-vars "origine=extra-vars"
```

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "extra-vars"
}
```

The `set_fact` task shows `ok` without an error, but changes nothing:
`--extra-vars` (22) is above `set_fact` (19). No task of the playbook can
change a variable passed on the command line.

</details>

## 📚 Exercise 5: a dict is replaced as a whole

Add to `essai/group_vars/dbservers.yml` a dict describing the database
backup:

```yaml
sauvegarde:
  heure: "02:00"
  retention: 7
  cible: /srv/backup
```

Create `essai/dict.yml`, which only wants to change the retention:

```yaml
---
- name: Changer la rétention
  hosts: db1.lab
  gather_facts: false
  vars:
    sauvegarde:
      retention: 30
  tasks:
    - name: Afficher sauvegarde
      ansible.builtin.debug:
        var: sauvegarde
```

**Before running it**, predict the keys of the dict displayed.

<details><summary>Answer</summary>

```text
TASK [Afficher sauvegarde] *****************************************************
ok: [db1.lab] => {
    "sauvegarde": {
        "retention": 30
    }
}
```

Only `retention` is left. The play's dict replaced the group's dict as a
whole: Ansible does not merge the dicts of two levels, it keeps the one from
the highest level.

</details>

To complete a dict instead of replacing it, start from a base dict and add
keys to it with the `combine` filter. In `essai/group_vars/dbservers.yml`,
rename `sauvegarde` to `sauvegarde_base`. In `essai/dict.yml`, replace the
`vars:` block with:

```yaml
  vars:
    sauvegarde: "{{ sauvegarde_base | combine({'retention': 30}) }}"
```

Run it and read the dict displayed.

<details><summary>Answer</summary>

```text
TASK [Afficher sauvegarde] *****************************************************
ok: [db1.lab] => {
    "sauvegarde": {
        "cible": "/srv/backup",
        "heure": "02:00",
        "retention": 30
    }
}
```

All three keys are there, and only `retention` changed. The name must
differ: a variable that reads itself,
`sauvegarde: "{{ sauvegarde | combine(…) }}"`, makes the task fail on
`Recursive loop detected in template`.

</details>

## 📚 Exercise 6: what `-vvv` tells

Run `essai/play.yml` again with `-vvv` and look for the word `vars_file` in
the output:

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/play.yml -vvv
```

It does not appear: this play loads no file through `vars_files:`. Create
`essai/vars/journal.yml`, which holds a single line,
`journal_niveau: info`. Add to `essai/play.yml` a `vars_files:` that loads
this file, run again with `-vvv` and look again.

<details><summary>Answer</summary>

```text
Read `vars_file` '/…/labs/ecrire-code/precedence-variables/essai/vars/journal.yml'.
```

`-vvv` tells which `vars_files:` files were read. It does not tell where the
final value of a variable comes from: no line links `origine` to its source.
For that, combine three tools: `ansible-inventory --host` for the inventory
side, a `debug` in the play for the final value, and the levels table to
understand the gap.

</details>

## 🧹 Cleanup

The exercises wrote nothing on db1.lab. Delete the course working folder:

```bash
rm -r labs/ecrire-code/precedence-variables/essai
```

## 🔍 Notes

- In the inventory, the host (10) wins over the group (7), which wins over
  `all` (5). The whole inventory stays below the play's `vars:` (12).
- `ansible-inventory --host` shows the inventory value. With `group_vars/`
  next to the playbook, it needs `--playbook-dir`.
- The level decides, not the order of the tasks: an `include_vars` (18) run
  after a `set_fact` (19) does not replace it.
- Nothing changes a variable passed through `--extra-vars` (22).
- A dict from a higher level replaces the whole dict. `combine` completes it,
  provided you start from a variable with another name.

## 🤔 Questions

1. A colleague set `origine` in `host_vars/db1.lab.yml` and does not
   understand why the playbook displays another value. What are your first
   two checks?

   <details><summary>Answer</summary>

   `ansible-inventory --host db1.lab`, with `--playbook-dir` if the files sit
   next to the playbook, to see whether the inventory really gives its value.
   Then look for the variable in the play: `vars:`, `vars_files:`,
   `set_fact`, `include_vars` and the command line are all above level 10.

   </details>

2. Why is `--extra-vars` the right tool for a one-off override, and a bad
   tool for a permanent setting?

   <details><summary>Answer</summary>

   It wins over everything without changing the repository: that is what you
   want for an emergency run. For a permanent setting, that strength becomes
   a flaw: the value lives on a command line, outside the repository, and no
   level can correct it any more.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **Roles**: `roles/<role>/defaults/main.yml` is level 2, the weakest, made
  to be overridden. `roles/<role>/vars/main.yml` is level 15, above
  `vars_files:`.
- **`vars_prompt`** (level 13): a value asked when the playbook starts.

## 🔍 Lint with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/precedence-variables/challenge/solution.yml
```

The `.ansible-lint` file at the repository root enforces the `production`
profile. The linter checks in particular full module names (FQCN), a `name:`
on every task and file modes written as strings.
