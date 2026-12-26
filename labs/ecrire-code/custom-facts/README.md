# Custom facts: facts.d and ansible_local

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

🔗 [**Ansible custom facts: facts.d/*.fact, INI vs Bash script, ansible_local**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/custom-facts/) (in French)

A custom fact is a `.fact` file you drop on the machine, in
`/etc/ansible/facts.d/`. On every fact gathering, Ansible reads it again and
stores its content under `ansible_local`. The file's mode decides what Ansible
does with it: in `0644`, it **reads** the file, which must be INI or JSON; in
`0755`, it **runs** it and reads what the script prints.

## 🎯 Goals

By the end of this lab, you will be able to:

1. **Drop** an INI custom fact and read it back with `filter=ansible_local`.
2. **Read** a fact back in the play that has just dropped it.
3. **Write** a fact script that prints JSON, and give it the right mode.
4. **Read** a fact whose name contains a dash.
5. **Recognise** a file that Ansible cannot read.
6. **Gather only** the custom facts with `gather_subset:`.

## 🔧 Preparation

The exercises drop files into `/etc/ansible/facts.d/` on **db1.lab**. Go to
the repository root, check that the machine answers, then create the course
working directory:

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/custom-facts/essai
```

The repository's `ansible.cfg` keeps facts **in a cache for 2 hours**. While
the cache is valid, Ansible does not gather again and the `Gathering Facts`
task does not appear. The `--flush-cache` option empties the cache at
start-up.

## 📚 Exercise 1: an INI custom fact

Create `labs/ecrire-code/custom-facts/essai/deposer-ini.yml`:

```yaml
---
- name: Déposer un custom fact INI
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer /etc/ansible/facts.d
      ansible.builtin.file:
        path: /etc/ansible/facts.d
        state: directory
        mode: "0755"

    - name: Déposer server.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/server.fact
        mode: "0644"
        content: |
          [meta]
          role = database
          environment = production

          [deployment]
          version = 1.4.2
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/deposer-ini.yml
```

Now display only db1's custom facts, with the `setup` module and its filter.
Write the command yourself.

<details><summary>Answer</summary>

```bash
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
db1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_local": {
            "server": {
                "deployment": {
                    "version": "1.4.2"
                },
                "meta": {
                    "environment": "production",
                    "role": "database"
                }
            }
        }
    },
    "changed": false
}
```

The file name without `.fact` becomes the `server` key, and each INI section
becomes a key below it. The full path reads `ansible_local.server.meta.role`.
The values of an INI file are always strings: `"1.4.2"`.

</details>

## 📚 Exercise 2: reading back in the same play

Create `labs/ecrire-code/custom-facts/essai/meme-play.yml`. The play displays
the same value three times: before dropping the file, right after, then after
a `setup` task:

```yaml
---
- name: Déposer un fact puis le lire dans le même play
  hosts: db1.lab
  become: true
  tasks:
    - name: Valeur avant le dépôt
      ansible.builtin.debug:
        msg: "avant : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"

    - name: Déposer couleur.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/couleur.fact
        mode: "0644"
        content: |
          [meta]
          teinte = bleu

    - name: Valeur après le dépôt
      ansible.builtin.debug:
        msg: "après dépôt : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"

    - name: Relire les facts
      ansible.builtin.setup:

    - name: Valeur après setup
      ansible.builtin.debug:
        msg: "après setup : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"
```

The `default('ABSENT')` filter displays that text when the value is missing,
instead of failing the task. **Before running it**, predict the three values:

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/meme-play.yml --flush-cache
```

<details><summary>Answer</summary>

```text
TASK [Valeur avant le dépôt] ***************************************************
ok: [db1.lab] => {
    "msg": "avant : ABSENT"
}

TASK [Déposer couleur.fact] ****************************************************
changed: [db1.lab]

TASK [Valeur après le dépôt] ***************************************************
ok: [db1.lab] => {
    "msg": "après dépôt : ABSENT"
}

TASK [Relire les facts] ********************************************************
ok: [db1.lab]

TASK [Valeur après setup] ******************************************************
ok: [db1.lab] => {
    "msg": "après setup : bleu"
}
```

The fact gathering at the start of the play happened before the file was
dropped. Dropping the file does not change the facts already in memory: a new
gathering is needed, here the `ansible.builtin.setup` task with no argument.

</details>

Run it again **without** `--flush-cache`. **Before running it**, predict the
three values.

<details><summary>Answer</summary>

```text
ok: [db1.lab] => {
    "msg": "avant : bleu"
}
...
ok: [db1.lab] => {
    "msg": "après dépôt : bleu"
}
...
ok: [db1.lab] => {
    "msg": "après setup : bleu"
}
```

All three values are `bleu`: the file is already on db1, and the cache kept
the facts read by `setup` during the previous run. A playbook that forgets the
`setup` task can therefore work on the second run and fail on a fresh
machine. Test with `--flush-cache`.

</details>

## 📚 Exercise 3: a fact script

A custom fact can be a script. Ansible runs it and reads what it prints, most
often JSON. Create `labs/ecrire-code/custom-facts/essai/deposer-script.yml`:

```yaml
---
- name: Déposer un custom fact dynamique
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer machine.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/machine.fact
        mode: "0755"
        content: |
          #!/bin/bash
          ???
```

Replace `???` with a script that prints a JSON object with two keys: `nom`,
the machine's short name (`hostname -s`), and `processeurs`, the number of
processors (`nproc`), **as a number**. A heredoc does the job: `cat <<FIN`
prints all the text up to the `FIN` line, replacing each `$(command)` with its
output.

Run the playbook, then display db1's custom facts.

<details><summary>Answer</summary>

```yaml
        content: |
          #!/bin/bash
          cat <<FIN
          {
            "nom": "$(hostname -s)",
            "processeurs": $(nproc)
          }
          FIN
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/deposer-script.yml
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
        "ansible_local": {
            "couleur": {
                "meta": {
                    "teinte": "bleu"
                }
            },
            "machine": {
                "nom": "db1",
                "processeurs": 1
            },
            "server": {
                ...
            }
        }
```

`"db1"` is in quotes in the JSON: it is a string. `$(nproc)` is left without
quotes: `processeurs` is a number.

</details>

Now change `mode: "0755"` to `mode: "0644"` in the playbook, run it again,
then display the custom facts again. **Before running it**, predict what
becomes of `machine`.

<details><summary>Answer</summary>

```text
[WARNING]: error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/machine.fact
db1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_local": {
            ...
            "machine": "error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/machine.fact",
            ...
```

In `0644`, Ansible no longer runs the script: it tries to read its text as INI
or JSON, and fails. Fact gathering succeeds anyway, and the value of `machine`
becomes that error message. The task that reads `ansible_local.machine.nom`
is the one that will fail. An INI file, on the other hand, stays in `0644`: in
`0755`, Ansible would try to run it.

</details>

Put `mode: "0755"` back and run the playbook again before going on.

## 📚 Exercise 4: a dash in the name

Create `labs/ecrire-code/custom-facts/essai/tiret.yml`:

```yaml
---
- name: Lire un fact dont le nom porte un tiret
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer mon-app.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/mon-app.fact
        mode: "0644"
        content: |
          [release]
          tag = v3.1

    - name: Relire les facts
      ansible.builtin.setup:

    - name: Afficher le tag
      ansible.builtin.debug:
        msg: "tag : {{ ansible_local.mon-app.release.tag }}"
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/tiret.yml
```

<details><summary>Answer</summary>

```text
TASK [Afficher le tag] *********************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'mon'
```

In `ansible_local.mon-app`, the dash is read as a subtraction: Ansible looks
for a `mon` key, then would subtract `app` from it.

</details>

Fix the expression to read the `mon-app` key in square brackets, then run it
again.

<details><summary>Answer</summary>

```yaml
        msg: "tag : {{ ansible_local['mon-app'].release.tag }}"
```

```text
TASK [Afficher le tag] *********************************************************
ok: [db1.lab] => {
    "msg": "tag : v3.1"
}
```

In square brackets and quotes, the name is a string, dash included. The rest
of the path goes back to dot notation.

</details>

## 📚 Exercise 5: a file Ansible cannot read

Create `labs/ecrire-code/custom-facts/essai/yaml.yml`, which drops a file
written in YAML:

```yaml
---
- name: Déposer un fact au format YAML
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer reseau.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/reseau.fact
        mode: "0644"
        content: |
          vlan: 120
          passerelle: 10.10.20.1
```

Run it, then display the custom facts. **Before running it**, predict the
value of `reseau`.

<details><summary>Answer</summary>

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/yaml.yml
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
[WARNING]: error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/reseau.fact
...
            "reseau": "error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/reseau.fact",
```

A static file must be INI or JSON: YAML is not recognised. The symptom is the
same as for a script in `0644`. When you see this message, check the file's
mode, then its format.

</details>

Remove this file before going on:

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/ansible/facts.d/reseau.fact state=absent"
```

## 📚 Exercise 6: gathering only the custom facts

Create `labs/ecrire-code/custom-facts/essai/local-seul.yml`:

```yaml
---
- name: Ne collecter que les custom facts
  hosts: db1.lab
  gather_subset:
    - "!all"
    - "!min"
    - local
  tasks:
    - name: Ce qui a été collecté
      ansible.builtin.debug:
        msg:
          - "custom facts : {{ ansible_local | list }}"
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
```

The `list` filter gives the names of the keys of `ansible_local`. **Before
running it**, predict the two lines.

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/local-seul.yml --flush-cache
```

<details><summary>Answer</summary>

```text
ok: [db1.lab] => {
    "msg": [
        "custom facts : ['couleur', 'machine', 'mon-app', 'server']",
        "systeme : non collecté"
    ]
}
```

The `local` subset only brings the custom facts. `!min` leaves out the base
set, which includes the distribution.

</details>

## 🧹 Cleanup

Remove the custom facts dropped by the course, then the working directory:

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/ansible/facts.d state=absent"
rm -r labs/ecrire-code/custom-facts/essai
```

## 🔍 Observations to note

- A custom fact lives on the machine, in `/etc/ansible/facts.d/<name>.fact`,
  and is read as `ansible_local.<name>.<section>.<key>`.
- In `0644`, Ansible reads the file (INI or JSON). In `0755`, it runs it and
  reads what the script prints.
- A badly read file does not fail fact gathering: its value becomes the
  message `error loading facts as JSON or ini`.
- A fact dropped during the play is only visible after a new
  `ansible.builtin.setup` task. The cache can hide that omission.
- A name with a dash is read in square brackets: `ansible_local['mon-app']`.

## 🤔 Questions to think about

1. Where should the version of the application installed on a machine go: in
   a custom fact, in `host_vars/`, or with `set_fact`?

   <details><summary>Answer</summary>

   In a custom fact, if it is the machine that knows which version it
   carries: the value stays on the machine from one run to the next.
   `host_vars/` suits a value you decide in advance and version in the
   repository. `set_fact` only lasts for the current run.

   </details>

2. A fact script is dropped into a directory where an ordinary user can
   write. What is the risk?

   <details><summary>Answer</summary>

   Facts are often gathered with `become: true`. That user could replace the
   script, which Ansible would then run as root. The directory and the scripts
   must belong to root.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **Another directory**: the `setup` module accepts `fact_path:` to read
  custom facts somewhere other than `/etc/ansible/facts.d/`.

## 🔍 Linting with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/custom-facts/challenge/solution.yml
```

The `.ansible-lint` file at the repository root enforces the `production`
profile. The linter checks in particular full module names (FQCN), a `name:`
on every task and file modes written as strings.
