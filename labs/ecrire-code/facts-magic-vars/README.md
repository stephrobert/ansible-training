# Facts and magic vars: ansible_facts, hostvars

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

🔗 [**Ansible facts and magic vars: ansible_facts, gather_subset, hostvars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/facts-magic-vars/) (in French)

At the start of every play, Ansible runs the `setup` module on the targeted
machines and stores their answers in the `ansible_facts` dictionary:
distribution, IP address, memory. **Magic vars** come from Ansible itself,
from the inventory and the play: `inventory_hostname`, `groups`, `hostvars`.
They exist even without fact gathering.

## 🎯 Goals

By the end of this lab, you will be able to:

1. **Display** a machine's facts with the `setup` module and its filter.
2. **Read** a fact with `ansible_facts['...']` and recognise the old syntax.
3. **Use** `inventory_hostname` and `groups`.
4. **Read** another machine's facts with `hostvars`, and fix the playbook that
   fails because nothing was gathered.
5. **Limit** fact gathering with `gather_subset:`.
6. **Predict** what `gather_facts: false` changes, with and without the cache.
7. **Tell** `ansible_play_batch` from `ansible_play_hosts`.

## 🔧 Preparation

The exercises target **web1.lab**, **web2.lab** and **db1.lab**, and write
nothing there: they display values with `debug`. Go to the repository root,
check that the machines answer, then create the course working directory:

```bash
cd $ANSIBLE_TRAINING
ansible web1.lab:web2.lab:db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/facts-magic-vars/essai
```

The repository's `ansible.cfg` keeps facts **in a cache for 2 hours**
(`gathering = smart` and `fact_caching = jsonfile`). While the cache is valid,
Ansible does not gather again, and the `Gathering Facts` task does not appear
in the output. The `--flush-cache` option empties the cache at start-up:
several exercises use it to start from scratch.

## 📚 Exercise 1: what the machine answers

Display web1's facts whose name starts with `ansible_distribution`:

```bash
ansible web1.lab -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

**Before running it**, predict one thing: will `ansible_distribution_version`
be a number or a string?

<details><summary>Answer</summary>

```text
web1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_distribution": "AlmaLinux",
        "ansible_distribution_file_parsed": true,
        "ansible_distribution_file_path": "/etc/redhat-release",
        "ansible_distribution_file_variety": "RedHat",
        "ansible_distribution_major_version": "9",
        "ansible_distribution_release": "Chartreuse Bobcat",
        "ansible_distribution_version": "9.9"
    },
    "changed": false
}
```

`"9.9"` is in quotes: it is a string. To compare versions, use the `version`
test, or `distribution_major_version` converted with `| int`.

</details>

Now display the facts whose name starts with `ansible_mem`. Write the command
yourself.

<details><summary>Answer</summary>

```bash
ansible web1.lab -m ansible.builtin.setup -a "filter=ansible_mem*"
```

```text
web1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_memfree_mb": 450,
        "ansible_memory_mb": {
            ...
        },
        "ansible_memtotal_mb": 950
    },
    "changed": false
}
```

Total memory is `ansible_memtotal_mb`, an integer in MB. Free memory changes
from one run to the next.

</details>

## 📚 Exercise 2: reading a fact in a playbook

Create `labs/ecrire-code/facts-magic-vars/essai/facts.yml`:

```yaml
---
- name: Lire les facts de web1
  hosts: web1.lab
  tasks:
    - name: Afficher quelques facts
      ansible.builtin.debug:
        msg:
          - "systeme : {{ ansible_facts['distribution'] }} {{ ansible_facts['distribution_version'] }}"
          - "noyau : {{ ansible_facts['kernel'] }}"
          - "processeurs : {{ ansible_facts['processor_vcpus'] }}"
          - "adresse : {{ ansible_facts['default_ipv4']['address'] }}"
          - "memoire : ??? Mo"
```

In a playbook, a fact is read **without the `ansible_` prefix**, as a key of
`ansible_facts`. Replace `???` with the expression that displays the total
memory seen in exercise 1, then run:

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/facts.yml --flush-cache
```

<details><summary>Answer</summary>

```yaml
          - "memoire : {{ ansible_facts['memtotal_mb'] }} Mo"
```

```text
TASK [Gathering Facts] *********************************************************
ok: [web1.lab]

TASK [Afficher quelques facts] *************************************************
ok: [web1.lab] => {
    "msg": [
        "systeme : AlmaLinux 9.9",
        "noyau : 5.14.0-741.27.1.el9_9.x86_64",
        "processeurs : 1",
        "adresse : 10.10.20.12",
        "memoire : 950 Mo"
    ]
}
```

`default_ipv4` is itself a dictionary: the keys are chained,
`['default_ipv4']['address']`.

</details>

Run the same command again **without** `--flush-cache`. Which task disappears?

<details><summary>Answer</summary>

`TASK [Gathering Facts]` no longer appears, and the recap goes from `ok=2` to
`ok=1`. web1's facts come from the cache filled by the previous run: the
displayed values are the same.

</details>

Finally, create `labs/ecrire-code/facts-magic-vars/essai/ancien.yml`, which
reads the same fact with the old syntax:

```yaml
---
- name: Ancienne forme des facts
  hosts: web1.lab
  tasks:
    - name: Afficher le système
      ansible.builtin.debug:
        msg: "systeme : {{ ansible_distribution }}"
```

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/ancien.yml
```

<details><summary>Answer</summary>

```text
[DEPRECATION WARNING]: INJECT_FACTS_AS_VARS default to `True` is deprecated, top-level facts will not be auto injected after the change. This feature will be removed from ansible-core version 2.24.
...
Use `ansible_facts["fact_name"]` (no `ansible_` prefix) instead.

ok: [web1.lab] => {
    "msg": "systeme : AlmaLinux"
}
```

The value is displayed, but Ansible announces that this syntax will be removed
in ansible-core 2.24. Write `ansible_facts['distribution']`.

</details>

## 📚 Exercise 3: magic vars

Create `labs/ecrire-code/facts-magic-vars/essai/magiques.yml`:

```yaml
---
- name: Variables magiques
  hosts: dbservers
  tasks:
    - name: Deux noms pour la même machine
      ansible.builtin.debug:
        msg:
          - "inventaire : {{ inventory_hostname }}"
          - "machine : {{ ansible_facts['hostname'] }}"

    - name: Les groupes de l'inventaire
      ansible.builtin.debug:
        msg:
          - "dbservers : {{ groups['dbservers'] }}"
          - "nombre de dbservers : {{ groups['dbservers'] | length }}"
          - "nombre total : {{ groups['all'] | length }}"
```

**Before running it**, predict the two names of the first task: are they the
same?

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/magiques.yml
```

<details><summary>Answer</summary>

```text
TASK [Deux noms pour la même machine] ******************************************
ok: [db1.lab] => {
    "msg": [
        "inventaire : db1.lab",
        "machine : db1"
    ]
}

TASK [Les groupes de l'inventaire] *********************************************
ok: [db1.lab] => {
    "msg": [
        "dbservers : ['db1.lab']",
        "nombre de dbservers : 1",
        "nombre total : 5"
    ]
}
```

`inventory_hostname` is the name written in the inventory, `db1.lab`. The
`hostname` fact is the name the machine gives itself, `db1`. It is
`inventory_hostname` that serves as the key in `groups` and `hostvars`.

`groups['dbservers']` is a list, and the `length` filter counts it.

</details>

The total is 5 although the lab has four VMs. Find the fifth host with
`ansible-inventory --graph`.

<details><summary>Answer</summary>

```text
@all:
  |--@ungrouped:
  |--@local:
  |  |--localhost
  |--@control:
  |  |--control-node.lab
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
  ...
```

The inventory also declares `localhost`, in the `local` group.
`groups['all']` counts every host of the inventory, even those the play does
not target.

</details>

## 📚 Exercise 4: another machine's facts

Create `labs/ecrire-code/facts-magic-vars/essai/voisin.yml`. The play runs on
web2 and wants to display db1's address:

```yaml
---
- name: Lire l'adresse d'une autre machine
  hosts: web2.lab
  tasks:
    - name: Adresse de db1
      ansible.builtin.debug:
        msg: "db1 répond sur {{ hostvars['db1.lab']['ansible_facts']['default_ipv4']['address'] }}"
```

**Before running it**, predict the result with an empty cache:

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/voisin.yml --flush-cache
```

<details><summary>Answer</summary>

```text
TASK [Adresse de db1] **********************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'default_ipv4'
```

The play only targets web2: Ansible gathered web2's facts only.
`hostvars['db1.lab']` exists, but its `ansible_facts` are empty, hence the
missing `default_ipv4`.

</details>

Fix the playbook: add, **before** the existing play, a play that targets
`db1.lab` and holds no task (`tasks: []`). Run again with `--flush-cache`.

<details><summary>Answer</summary>

```yaml
---
- name: Collecter les facts de db1
  hosts: db1.lab
  tasks: []

- name: Lire l'adresse d'une autre machine
  hosts: web2.lab
  tasks:
    - name: Adresse de db1
      ansible.builtin.debug:
        msg: "db1 répond sur {{ hostvars['db1.lab']['ansible_facts']['default_ipv4']['address'] }}"
```

```text
PLAY [Collecter les facts de db1] **********************************************

TASK [Gathering Facts] *********************************************************
ok: [db1.lab]

PLAY [Lire l'adresse d'une autre machine] **************************************

TASK [Gathering Facts] *********************************************************
ok: [web2.lab]

TASK [Adresse de db1] **********************************************************
ok: [web2.lab] => {
    "msg": "db1 répond sur 10.10.20.14"
}
```

The first play has no task, but its fact gathering takes place: db1's facts
are now in `hostvars`, for the rest of the playbook.

</details>

Remove the first play you just added, then run again **without**
`--flush-cache`. **Before running it**, predict: does the task fail as it did
the first time?

<details><summary>Answer</summary>

```text
TASK [Adresse de db1] **********************************************************
ok: [web2.lab] => {
    "msg": "db1 répond sur 10.10.20.14"
}
```

The task succeeds: db1's facts come from the cache, filled by the previous
run. The same playbook would fail on another machine, or here in two hours. A
playbook that reads `hostvars` must gather what it reads itself. Test it with
`--flush-cache`.

</details>

## 📚 Exercise 5: limiting fact gathering with `gather_subset:`

Create `labs/ecrire-code/facts-magic-vars/essai/subset.yml`:

```yaml
---
- name: Limiter la collecte
  hosts: web1.lab
  gather_subset:
    - "!all"
    - "!min"
    - network
  tasks:
    - name: Ce qui a été collecté
      ansible.builtin.debug:
        msg:
          - "adresse : {{ ansible_facts['default_ipv4']['address'] | default('non collecté') }}"
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
          - "memoire : {{ ansible_facts['memtotal_mb'] | default('non collecté') }}"
```

The `default('non collecté')` filter displays that text ("not gathered") when
the value is missing, instead of failing the task. **Before running it**,
predict which of the three lines will display « non collecté »:

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/subset.yml --flush-cache
```

<details><summary>Answer</summary>

```text
TASK [Ce qui a été collecté] ***************************************************
ok: [web1.lab] => {
    "msg": [
        "adresse : 10.10.20.12",
        "systeme : AlmaLinux",
        "memoire : non collecté"
    ]
}
```

Only the memory is missing: it belongs to the `hardware` subset. The address
comes from `network`. The distribution is there too: gathering `network`
brings a few identity facts with it, such as the distribution, the kernel and
the machine name.

</details>

Change the `gather_subset:` list so that the memory is gathered too, without
going back to `all`, then run again with `--flush-cache`.

<details><summary>Answer</summary>

```yaml
  gather_subset:
    - "!all"
    - "!min"
    - network
    - hardware
```

```text
ok: [web1.lab] => {
    "msg": [
        "adresse : 10.10.20.12",
        "systeme : AlmaLinux",
        "memoire : 950"
    ]
}
```

</details>

## 📚 Exercise 6: a play without fact gathering

Create `labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml`:

```yaml
---
- name: Play sans collecte
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Un fact et une variable magique
      ansible.builtin.debug:
        msg:
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
          - "inventaire : {{ inventory_hostname }}"
```

Run it twice, first without options, then with `--flush-cache`. **Before
running it**, predict the two lines of each run.

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml --flush-cache
```

<details><summary>Answer</summary>

First run:

```text
ok: [web1.lab] => {
    "msg": [
        "systeme : AlmaLinux",
        "inventaire : web1.lab"
    ]
}
```

Second run, cache emptied:

```text
ok: [web1.lab] => {
    "msg": [
        "systeme : non collecté",
        "inventaire : web1.lab"
    ]
}
```

`gather_facts: false` prevents gathering, but not reading the cache: the first
run finds the distribution gathered in exercise 5. Once the cache is emptied,
the fact no longer exists. `inventory_hostname` answers in both cases: a magic
var does not depend on fact gathering.

</details>

## 📚 Exercise 7: hosts of the batch and of the play

Create `labs/ecrire-code/facts-magic-vars/essai/vagues.yml`. `serial: 2` runs
the play in batches of two machines:

```yaml
---
- name: Jouer par vagues de deux
  hosts: webservers:dbservers
  gather_facts: false
  serial: 2
  tasks:
    - name: Hôtes de la vague et du play
      ansible.builtin.debug:
        msg: "vague : {{ ansible_play_batch }} / play : {{ ansible_play_hosts }}"
```

**Before running it**, predict what db1 displays, as it comes in the second
batch.

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/vagues.yml
```

<details><summary>Answer</summary>

```text
TASK [Hôtes de la vague et du play] ********************************************
ok: [web1.lab] => {
    "msg": "vague : ['web1.lab', 'web2.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}
ok: [web2.lab] => {
    "msg": "vague : ['web1.lab', 'web2.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}

PLAY [Jouer par vagues de deux] ************************************************

TASK [Hôtes de la vague et du play] ********************************************
ok: [db1.lab] => {
    "msg": "vague : ['db1.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}
```

`ansible_play_batch` only holds the current batch. `ansible_play_hosts` holds
every host of the play, in every batch. The old `play_hosts` variable matches
`ansible_play_batch`, and it is deprecated.

</details>

## 🧹 Cleanup

The exercises wrote nothing on the machines. Delete the course working
directory:

```bash
rm -r labs/ecrire-code/facts-magic-vars/essai
```

## 🔍 Observations to note

- A fact is read as `ansible_facts['name']`, without the `ansible_` prefix.
  The old `ansible_name` syntax prints a deprecation warning.
- `inventory_hostname` is the inventory name. `groups['group']` is a list,
  which `length` counts.
- `hostvars['host']['ansible_facts']` is only filled if that host was
  gathered, in this run or in the cache.
- The repository's fact cache lasts 2 hours. `--flush-cache` empties it.
- `gather_subset:` reduces fact gathering. `network` brings the address and a
  few identity facts, `hardware` the memory.

## 🤔 Questions to think about

1. A colleague tells you: "my playbook reads `hostvars['db1.lab']` and works
   fine on my machine". In CI, it fails. What is the most likely cause, and how
   can they reproduce it on their machine?

   <details><summary>Answer</summary>

   Their playbook does not gather db1's facts, and it works on their machine
   thanks to the fact cache. CI starts from an empty cache. They reproduce it
   with `--flush-cache`, then fix it with a first play on db1.

   </details>

2. A play only uses the machines' IP address. Why give it `gather_subset:`
   rather than `gather_facts: false`?

   <details><summary>Answer</summary>

   With `gather_facts: false`, the address would not exist, except in the
   cache. `gather_subset:` with `network` gathers the address without the
   memory, the disks or the mount points.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **Custom facts**: a machine can publish its own facts, dropped into
  `/etc/ansible/facts.d/` and stored under `ansible_local`. That is the topic
  of the `ecrire-code-custom-facts` lab.

## 🔍 Linting with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/facts-magic-vars/challenge/solution.yml
```

The `.ansible-lint` file at the repository root enforces the `production`
profile. The linter checks in particular full module names (FQCN), a `name:`
on every task and file modes written as strings.
