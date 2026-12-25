# register and set_fact: capture and create variables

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

🔗 [**Ansible register and set_fact: capture, lifetime, cacheable**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/register-set-fact/) (in French)

`register:` stores the result of a task in a variable: return code, output,
`changed` state, and the fields specific to the module. `set_fact:` creates a
variable during the run, often from those results. Both are attached to the
**machine** and stay available until the end of the run, including in the
following plays.

## 🎯 Goals

By the end of this lab, you will be able to:

1. **Capture** the result of a command and read its fields.
2. **Stop** a read-only command from reporting `changed`.
3. **Read** what `register:` captures in a loop.
4. **Combine** two results with `set_fact:`.
5. **Tell** how far a registered variable stays visible.
6. **Place** `set_fact:` in the precedence order.
7. **Keep** a fact from one run to the next with `cacheable: true`.

## 🔧 Preparation

Go to the repository root, check that db1 answers, then create the course
working directory:

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/register-set-fact/essai
```

The playbooks of this course set `gather_facts: false`: none of them needs
facts, all values come from the commands they run.

## 📚 Exercise 1: capturing a command

Create `labs/ecrire-code/register-set-fact/essai/register.yml`:

```yaml
---
- name: Capturer le résultat d'une commande
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire la version d'OpenSSL
      ansible.builtin.command: openssl version
      register: ssl_result

    - name: Afficher toute la variable
      ansible.builtin.debug:
        var: ssl_result

    - name: Afficher seulement la sortie
      ansible.builtin.debug:
        msg: "openssl : {{ ssl_result.??? }}"
```

Replace `???` with the field that holds what the command printed. Run the
playbook once to see the whole variable:

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/register.yml
```

<details><summary>Answer</summary>

```text
ok: [db1.lab] => {
    "ssl_result": {
        "changed": true,
        "cmd": [
            "openssl",
            "version"
        ],
        "delta": "0:00:00.011529",
        "end": "...",
        "failed": false,
        "msg": "",
        "rc": 0,
        "start": "...",
        "stderr": "",
        "stderr_lines": [],
        "stdout": "OpenSSL 3.5.9 ...",
        "stdout_lines": [
            "OpenSSL 3.5.9 ..."
        ]
    }
}
```

The field is `stdout`, the output as one string. `stdout_lines` gives the same
output split into lines, `rc` the return code, `stderr` the errors.

```yaml
        msg: "openssl : {{ ssl_result.stdout }}"
```

</details>

Look at the `PLAY RECAP`, then run the playbook again. **Before running it**,
predict the value of `changed`.

<details><summary>Answer</summary>

```text
db1.lab                    : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`changed=1` on every run. The `command` module does not know what the command
does: it always reports a change. For a command that only reads, that is
wrong, and the playbook is no longer idempotent.

</details>

Add `changed_when: false` under `register: ssl_result`, then run it again.

<details><summary>Answer</summary>

```text
db1.lab                    : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The variable now holds `"changed": false` and one more field,
`"changed_when_result": false`.

</details>

## 📚 Exercise 2: acting on a result

Create `labs/ecrire-code/register-set-fact/essai/stat.yml`. The `stat` module
looks at a file without changing it. The last task carries `when:`, which the
next module covers in detail: the task only runs if the condition is true.

```yaml
---
- name: Agir selon l'état d'un fichier
  hosts: db1.lab
  become: true
  gather_facts: false
  vars:
    chemin: /etc/passwd
  tasks:
    - name: Regarder le fichier
      ansible.builtin.stat:
        path: "{{ chemin }}"
      register: fichier

    - name: Afficher ce que stat a vu
      ansible.builtin.debug:
        msg: "{{ chemin }} existe : {{ fichier.stat.exists }}"

    - name: Écrire un compte rendu si le fichier existe
      ansible.builtin.copy:
        content: "{{ chemin }} fait {{ fichier.stat.size }} octets\n"
        dest: /tmp/register-stat.txt
        mode: "0644"
      when: fichier.stat.exists
```

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/stat.yml
```

The fields of `stat` are stored under `.stat`: `exists`, `size`, `mode`,
`isdir`… Run it again on a file that does not exist. **Before running it**,
predict what the last two tasks do.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/stat.yml -e chemin=/etc/absent
```

<details><summary>Answer</summary>

```text
TASK [Afficher ce que stat a vu] ***********************************************
ok: [db1.lab] => {
    "msg": "/etc/absent existe : False"
}

TASK [Écrire un compte rendu si le fichier existe] *****************************
skipping: [db1.lab]
```

`stat` succeeds even if the file does not exist: it says so in `exists`. The
condition is false, the task is skipped. So it never reads
`fichier.stat.size`, which does not exist for a missing file.

</details>

## 📚 Exercise 3: capturing in a loop

Create `labs/ecrire-code/register-set-fact/essai/boucle.yml`. The first task
carries `loop:`, which the next module covers in detail: it runs once per
item in the list, with the item in `item`.

```yaml
---
- name: Capturer dans une boucle
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire l'état de trois services
      ansible.builtin.command: "systemctl is-active {{ item }}"
      loop:
        - sshd
        - chronyd
        - httpd
      register: services
      changed_when: false
      failed_when: false

    - name: Lire la sortie comme sans boucle
      ansible.builtin.debug:
        msg: "{{ services.stdout }}"
```

`failed_when: false` keeps the task successful when a service is stopped:
`systemctl is-active` then exits with a non-zero code.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/boucle.yml
```

<details><summary>Answer</summary>

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'stdout'
```

With a loop, `register:` does not store one result but a list of results,
under `results`. There is no `stdout` at the top level.

</details>

Fix the last task to display the list of the three outputs. The
`map(attribute='stdout')` filter takes the `stdout` field of each item, and
`list` turns it into a list. Then add a task that displays the name and the
return code of the third run: `results[2]`, with its `item` and `rc` fields.

<details><summary>Answer</summary>

```yaml
    - name: Lire les trois sorties
      ansible.builtin.debug:
        msg: "{{ services.results | map(attribute='stdout') | list }}"

    - name: Lire le troisième passage
      ansible.builtin.debug:
        msg: "{{ services.results[2].item }} : rc={{ services.results[2].rc }}"
```

```text
ok: [db1.lab] => {
    "msg": [
        "active",
        "active",
        "inactive"
    ]
}
...
ok: [db1.lab] => {
    "msg": "httpd : rc=3"
}
```

httpd is not installed on db1: `systemctl` reports it `inactive` and exits
with 3.

</details>

## 📚 Exercise 4: combining two results

Create `labs/ecrire-code/register-set-fact/essai/set-fact.yml`:

```yaml
---
- name: Assembler deux résultats
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire le compte de connexion
      ansible.builtin.command: id -un
      register: compte
      changed_when: false

    - name: Lire le nombre de processeurs
      ansible.builtin.command: nproc
      register: cpu
      changed_when: false

    - name: Assembler les deux valeurs
      ansible.builtin.set_fact:
        resume: ???

    - name: Afficher le fact
      ansible.builtin.debug:
        var: resume
```

Replace `???` so that `resume` holds the account, a slash, then the number of
processors, for example `deploy/4`.

<details><summary>Answer</summary>

```yaml
        resume: "{{ compte.stdout }}/{{ cpu.stdout }}"
```

```text
ok: [db1.lab] => {
    "resume": "root/1"
}
```

The account is `root`: the repository's `ansible.cfg` enables `become`, so
the commands run as root. The quotes are required: a YAML value that starts
with `{{` must be a string. `resume` is available from the next task on.

</details>

## 📚 Exercise 5: how far a variable stays visible

Create `labs/ecrire-code/register-set-fact/essai/portee.yml`, with three plays:

```yaml
---
- name: Premier play, sur db1
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire le noyau
      ansible.builtin.command: uname -r
      register: noyau
      changed_when: false

    - name: Créer un fact
      ansible.builtin.set_fact:
        role_machine: base de données

- name: Second play, toujours sur db1
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Relire les deux variables
      ansible.builtin.debug:
        msg: "{{ role_machine | default('ABSENT') }} / {{ noyau.stdout | default('ABSENT') }}"

- name: Troisième play, sur web1
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Lire le fact sur web1
      ansible.builtin.debug:
        msg: "ici : {{ role_machine | default('ABSENT') }}"

    - name: Lire le fact de db1
      ansible.builtin.debug:
        msg: "chez db1 : {{ hostvars['db1.lab']['role_machine'] }}"
```

The `default('ABSENT')` filter displays that text when the variable does not
exist. **Before running it**, predict the three messages.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/portee.yml
```

<details><summary>Answer</summary>

```text
TASK [Relire les deux variables] ***********************************************
ok: [db1.lab] => {
    "msg": "base de données / 5.14.0-...el9_....x86_64"
}
...
TASK [Lire le fact sur web1] ***************************************************
ok: [web1.lab] => {
    "msg": "ici : ABSENT"
}

TASK [Lire le fact de db1] *****************************************************
ok: [web1.lab] => {
    "msg": "chez db1 : base de données"
}
```

A registered variable and a `set_fact` do not stop at the end of the play:
they stay attached to db1 for the whole run. Another machine does not have
them, but can read them from db1 through `hostvars`. When `ansible-playbook`
ends, both are gone.

</details>

## 📚 Exercise 6: who wins

Create `labs/ecrire-code/register-set-fact/essai/precedence.yml`:

```yaml
---
- name: Qui gagne
  hosts: db1.lab
  gather_facts: false
  vars:
    couleur: bleu
  tasks:
    - name: Valeur de départ
      ansible.builtin.debug:
        msg: "avant : {{ couleur }}"

    - name: Recalculer la couleur
      ansible.builtin.set_fact:
        couleur: vert

    - name: Valeur après set_fact
      ansible.builtin.debug:
        msg: "après set_fact : {{ couleur }}"
```

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/precedence.yml
```

The output gives `avant : bleu`, then `après set_fact : vert`. In the
precedence order of the Ansible documentation, the play's `vars:` are at
level 12, `vars_files:` at 14, `set_fact` and registered variables at 19,
extra vars (`-e`) at 22. Run it again with an extra var. **Before running
it**, predict the two messages.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/precedence.yml -e couleur=rouge
```

<details><summary>Answer</summary>

```text
ok: [db1.lab] => {
    "msg": "avant : rouge"
}
...
ok: [db1.lab] => {
    "msg": "après set_fact : rouge"
}
```

`-e` always wins, even over a `set_fact` set afterwards. The `set_fact` task
succeeds, but its value never shows.

</details>

## 📚 Exercise 7: keeping a fact from one run to the next

The repository's `ansible.cfg` keeps facts **in a cache for 2 hours**, in
`.ansible_facts/`. `cacheable: true` stores a `set_fact` in that cache. Create
`labs/ecrire-code/register-set-fact/essai/cache.yml`:

```yaml
---
- name: Garder un fact d'une exécution à l'autre
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire la date du jour
      ansible.builtin.command: date +%F
      register: jour
      changed_when: false

    - name: Fact gardé dans le cache
      ansible.builtin.set_fact:
        dernier_passage: "{{ jour.stdout }}"
        cacheable: true

    - name: Fact oublié à la fin
      ansible.builtin.set_fact:
        passage_ephemere: "{{ jour.stdout }}"
```

Then `labs/ecrire-code/register-set-fact/essai/lire-cache.yml`, which only
reads:

```yaml
---
- name: Relire dans une autre exécution
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Afficher les deux facts
      ansible.builtin.debug:
        msg:
          - "dernier_passage : {{ ansible_facts['dernier_passage'] | default('ABSENT') }}"
          - "passage_ephemere : {{ passage_ephemere | default('ABSENT') }}"
```

A fact read back from the cache is stored under `ansible_facts`. Reading it by
its bare name, `dernier_passage`, still works, but displays an
`INJECT_FACTS_AS_VARS` warning: that form goes away in ansible-core 2.24.

Run the first one while emptying the cache, then the second. **Before running
them**, predict the two lines.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/cache.yml --flush-cache
ansible-playbook labs/ecrire-code/register-set-fact/essai/lire-cache.yml
```

<details><summary>Answer</summary>

```text
ok: [db1.lab] => {
    "msg": [
        "dernier_passage : <today's date, YYYY-MM-DD>",
        "passage_ephemere : ABSENT"
    ]
}
```

Only the `cacheable` fact survived the end of the first run.

</details>

The cache can also be read without a playbook, with an ad hoc command on
`localhost`:

```bash
ansible localhost -m ansible.builtin.debug -a "msg={{ hostvars['db1.lab']['ansible_facts']['dernier_passage'] | default('ABSENT') }}"
```

Do not open the files in `.ansible_facts/`: their format is internal to
ansible-core. Since 2.21, the whole content is a single escaped JSON string,
under a `__payload__` key, unreadable by eye.

Finally, run `lire-cache.yml` again with `--flush-cache`. **Before running
it**, predict the value of `dernier_passage`.

<details><summary>Answer</summary>

```text
        "dernier_passage : ABSENT",
        "passage_ephemere : ABSENT"
```

`--flush-cache` empties the cache at start-up: the fact is lost. Without a
configured cache, `cacheable: true` keeps nothing from one run to the next.

</details>

## 🧹 Cleanup

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/register-stat.txt state=absent"
rm -r labs/ecrire-code/register-set-fact/essai
```

## 🔍 Observations to note

- `register:` captures `rc`, `stdout`, `stdout_lines`, `stderr`, `changed`,
  `failed`, and the fields specific to the module (`stat.exists` for `stat`).
- A read-only command carries `changed_when: false`, otherwise it reports a
  change on every run.
- In a loop, the result is a list under `results`.
- `register:` and `set_fact:` stay attached to the machine until the end of
  the run, from one play to the next. Another machine reads them through
  `hostvars`.
- `set_fact` is at level 19 of the precedence: it beats the play's `vars:`,
  but never `-e`.
- `cacheable: true` only keeps a fact from one run to the next if a
  persistent fact cache is configured.

## 🤔 Questions to think about

1. A loop installs five packages with `register: paquets`. How do you display
   only the ones that changed?

   <details><summary>Answer</summary>

   With `paquets.results | selectattr('changed') | map(attribute='item') | list`:
   `selectattr('changed')` keeps the runs whose `changed` is true.

   </details>

2. A `set_fact` does not change a value you see passed with `-e` in CI. Why?

   <details><summary>Answer</summary>

   Extra vars are at level 22, above `set_fact` (19). They always win: the
   task succeeds, but its value stays hidden.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`from_json`**: a command that prints JSON is read with
  `result.stdout | from_json`, which returns a structure you can work with.

## 🔍 Linting with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/register-set-fact/challenge/solution.yml
```

The `.ansible-lint` file at the repository root enforces the `production`
profile. The linter checks in particular full module names (FQCN), a `name:`
on every task and file modes written as strings.
