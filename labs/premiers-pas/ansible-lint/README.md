# ansible-lint: fix a playbook before you run it

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. Single prerequisite: the
> lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the root of the
> repository (see the [root README](../../../README.md#installation)).

## 🧠 Reminder

🔗 [**ansible-lint from your first playbook: build the right reflex**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/ansible-lint/)

`ansible-lint` reads a playbook without running it and reports what is likely
to go wrong. Each finding gives the name of a **rule**, the file, a line and
the task concerned. The exit code tells whether the check passed: `0` with no
blocking finding, `2` as soon as one remains.

| What you type | What it does |
| --- | --- |
| `ansible-lint avis.yml` | checks the file and lists the findings |
| `ansible-lint --fix avis.yml` | fixes in the file what it can fix on its own |
| a `.ansible-lint` file next to it | sets up the check: profile, enabled rules, what blocks |

## 🎯 Goals

By the end of this lab, you will be able to:

1. Read a finding and find the line that is actually wrong.
2. Tell what `--fix` corrects from what it leaves to you.
3. Write the permissions of a file and of a folder in the expected form.
4. Declare a command that only reads, and name a task.
5. Write a `.ansible-lint` that stops the command on a misspelled argument.
6. Say what ansible-lint does not see.

## 🔧 Setup

The exercises target **web1.lab** and **web2.lab**, the `webservers` group.
The challenge targets db1.lab: you do not touch it during the course.

`dsoxlab run` created the `essai/` folder and its playbook, `avis.yml`:

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-lint/essai
```

This folder holds its own, empty, git repository. ansible-lint stops at the
first folder that contains a `.git`: it does not read the `.ansible-lint` at
the root of the catalog, and you start from a check with no settings.
`ansible-playbook` still finds the catalog's inventory.

The repository configuration adds a date line under each `TASK` and timing
summaries at the end of the playbook. The outputs below are shortened: no date
lines, no timing summaries, no blank lines.

## 📚 Exercise 1: it runs, look closer

Open `avis.yml`: it creates a notice folder, drops tonight's notice in it,
then asks the server how long it has been up. Run it **twice**:

```bash
ansible-playbook avis.yml
ansible-playbook avis.yml
```

The second run ends like this:

```text
TASK [creer le dossier des avis] ***********************************************
ok: [web1.lab]
ok: [web2.lab]
TASK [Deposer l'avis du soir] **************************************************
ok: [web1.lab]
ok: [web2.lab]
TASK [command] *****************************************************************
changed: [web1.lab]
changed: [web2.lab]
TASK [Afficher la reponse du serveur] ******************************************
ok: [web1.lab] => {
    "marche.stdout": " 20:22:07 up 4 min,  0 users,  load average: 0.20, 0.28, 0.14"
}
...
PLAY RECAP *********************************************************************
web1.lab                   : ok=4    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

No error. Now look at the permissions of the folder it created:

```bash
ansible webservers -m ansible.builtin.command -a "ls -ld /srv/avis"
```

```text
web2.lab | CHANGED | rc=0 >>
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
web1.lab | CHANGED | rc=0 >>
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
```

The playbook asked for `mode: 755`. **Before opening the answer**, read these
permissions: who can write into this folder? Is it what you expected from
`755`?

<details><summary>Answer</summary>

After the `d` of the folder, the letters go three by three: `-wx` for root,
`rw-` for the group, `-wt` for other accounts. The `w` in that last group
means that **every other account can write** into the folder. The `t` is a
special permission nobody asked for. That is far from `drwxr-xr-x`, what
`chmod 755` would have set.

Written without a leading zero or quotes, `755` is read as an ordinary
number, in base ten. Converted to the base eight of permissions, it is `1363`.
The playbook runs, and it sets wrong permissions.

The second run also reports `changed=1` although nothing moved: the `command`
task always declares itself changed.

</details>

## 📚 Exercise 2: read a finding

```bash
ansible-lint avis.yml
```

```text
WARNING  Listing 8 violation(s) that are fatal
Read documentation for instructions on how to ignore specific rule violations.
# Rule Violation Summary
  1 name profile:basic tags:idiom
  1 name profile:basic tags:idiom
  1 risky-file-permissions profile:basic tags:unpredictability
  1 risky-octal profile:basic tags:formatting
  1 no-changed-when profile:basic tags:command-shell,idempotency
  3 fqcn profile:basic tags:formatting
Failed: 8 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
name[casing]: All names should start with an uppercase letter.
avis.yml:6:13 Task/Handler: creer le dossier des avis
risky-octal: `mode: 755` should have a string value with leading zero `mode: "01363"` or use symbolic mode.
avis.yml:6 Task/Handler: creer le dossier des avis
fqcn[action-core]: Use FQCN for builtin module actions (file).
avis.yml:7:7 Use `ansible.builtin.file` or `ansible.legacy.file` instead.
risky-file-permissions: File permissions unset or incorrect.
avis.yml:14 Task/Handler: Deposer l'avis du soir
fqcn[action-core]: Use FQCN for builtin module actions (copy).
avis.yml:15:7 Use `ansible.builtin.copy` or `ansible.legacy.copy` instead.
fqcn[action-core]: Use FQCN for builtin module actions (command).
avis.yml:21:7 Use `ansible.builtin.command` or `ansible.legacy.command` instead.
name[missing]: All tasks should be named.
avis.yml:21 Task/Handler: command uptime
no-changed-when: Commands should not change things if nothing needs doing.
avis.yml:21 Task/Handler: command uptime
```

The exit code is `2` (`echo $?` to read it). Take the finding about the
folder permissions and answer:

1. Which rule raises it?
2. Which task does it point at?
3. On which line of the file is the mistake really?

<details><summary>Answer</summary>

1. `risky-octal`, the first line of the finding.
2. `creer le dossier des avis`, after `Task/Handler:`.
3. The finding says `avis.yml:6`, the line where the task **starts**, its
   `- name:`. The mistake is six lines further down, line 12: `mode: 755`.

The `fqcn` findings carry a column number (`7:7`) and point at the faulty
word itself. `risky-octal`, `risky-file-permissions`, `name[missing]` and
`no-changed-when` point at the whole task: the mistake is somewhere inside.

</details>

## 📚 Exercise 3: predict `--fix`

The `--fix` option fixes in the file what ansible-lint can fix on its own.
**Before running it**, sort the eight findings into two columns: those it
will fix, those it will leave to you.

Then run ansible-lint with this option on `avis.yml`, and compare with your
sorting.

<details><summary>Answer</summary>

```text
ERROR    Rule specific fix not applied for: name[missing]/task avis.yml:21[/]
WARNING  Listing 4 violation(s) that are fatal
...
Modified 1 file.
...
Failed: 4 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
risky-octal: `mode: 755` should have a string value with leading zero `mode: "01363"` or use symbolic mode.
avis.yml:6 Task/Handler: creer le dossier des avis
risky-file-permissions: File permissions unset or incorrect.
avis.yml:14 Task/Handler: Deposer l'avis du soir
name[missing]: All tasks should be named.
avis.yml:21 Task/Handler: command uptime
no-changed-when: Commands should not change things if nothing needs doing.
avis.yml:21 Task/Handler: command uptime
```

| Fixed by `--fix` | Left to you |
| --- | --- |
| `name[casing]`: `creer` becomes `Creer` | `risky-octal` |
| the three `fqcn`: `file`, `copy` and `command` get their full `ansible.builtin.` name | `risky-file-permissions` |
| | `name[missing]` |
| | `no-changed-when` |

The `ERROR` line says it for `name[missing]`: ansible-lint cannot make up the
name of a task.

What `--fix` corrects changed nothing on the servers: a capital letter, a
longer module name. What it leaves needs a decision only you can make: which
permissions, does this command change the machine, what is this task called.
Two of them are about permissions set on the servers.

</details>

## 📚 Exercise 4: fix permissions

The `risky-octal` finding suggests a value: `mode: "01363"`. Replace
`mode: 755` with that value, then check, run the playbook and read the
permissions again with the `ls -ld` command from exercise 1. What do you see?

<details><summary>Answer</summary>

The `risky-octal` finding is gone. The playbook answers `ok` on the folder
task, with no change, and the permissions stay:

```text
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
```

`"01363"` is the value `755` already set. ansible-lint wrote the same number
in the form it expects: the finding goes quiet, the mistake stays.

</details>

Now write the right value. The wanted effect: root reads, writes and enters
the folder; every other account enters it and reads its content, without
writing anything in it.

To go from words to digits: read is 4, write 2, enter or execute 1. Add them
up for root, then for the group, then for the others. The lesson
[reading Linux permissions](https://www.stephane-robert.info/docs/admin-serveurs/linux/fondamentaux/utilisateurs-droits-processus/permissions-linux/)
details this sum.

<details><summary>Answer</summary>

```yaml
        mode: "0755"
```

The leading zero says "base eight", the quotes stop YAML from turning it into
a number. On the next run, the folder task reports `changed`, then:

```text
web1.lab | CHANGED | rc=0 >>
drwxr-xr-x. 2 root root 25 Dec 30 20:22 /srv/avis
```

</details>

## 📚 Exercise 5: give permissions to a file that has none

The `risky-file-permissions` finding points at the copy of tonight's notice:
it does not say which permissions to set. Add the missing line. The wanted
effect: root reads and writes the file, everyone else reads it. The argument
has the same name as in exercise 4. Run the playbook, then read the file's
permissions:

```bash
ansible webservers -m ansible.builtin.command -a "ls -l /srv/avis"
```

<details><summary>Answer</summary>

```yaml
    - name: Deposer l'avis du soir
      ansible.builtin.copy:
        content: "Maintenance ce soir\n"
        dest: /srv/avis/ce-soir.txt
        owner: root
        group: root
        mode: "0644"
```

The check now shows only two findings, both on the `uptime` command. The
playbook answers `ok` on the copy: the file already had these permissions.

```text
-rw-r--r--. 1 root root 20 Dec 30 20:22 ce-soir.txt
```

Without `mode:`, the permissions depend on the default settings of the target
machine. The added line changes nothing here, but it guarantees the same
result on every machine.

</details>

## 📚 Exercise 6: the command that only reads

`uptime` reads the state of the server and changes nothing. Yet the task
reports `changed` on every run. Add to this task the keyword that declares it
without effect, the one the lesson uses, then run the playbook again until
you get `changed=0`.

<details><summary>Answer</summary>

```yaml
    - ansible.builtin.command: uptime
      register: marche
      changed_when: false
```

```text
web1.lab                   : ok=4    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The `no-changed-when` finding is gone.

</details>

Why would the same keyword be wrong on a command that writes, for example a
command that creates an account?

<details><summary>Answer</summary>

Ansible would report `ok` although the machine changed. The `PLAY RECAP`
would lie, and nothing that depends on a change would trigger: a handler that
restarts a service, for example. `changed_when: false` is for commands that
only read.

</details>

## 📚 Exercise 7: name a task

One finding is left, the one `--fix` could not fix. Fix it.

<details><summary>Answer</summary>

```yaml
    - name: Demander depuis quand le serveur tourne
      ansible.builtin.command: uptime
      register: marche
      changed_when: false
```

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'.
```

The name also shows up in the playbook output, instead of
`TASK [ansible.builtin.command]`.

</details>

## 📚 Exercise 8: make the stop automatic

Add this task at the end of `avis.yml`, with a blank line before it. It holds
a typo: `pth:` instead of `path:`. Leave it.

```yaml
    - name: Indiquer le contact d'astreinte
      ansible.builtin.lineinfile:
        pth: /srv/avis/contact.txt
        line: "Astreinte : poste 30"
        create: true
        mode: "0644"
```

Chain the check and the run: `&&` only runs the playbook if ansible-lint
exits with `0`.

```bash
ansible-lint avis.yml && ansible-playbook avis.yml
```

```text
WARNING  Listing 1 violation(s) that are fatal
...
Passed: 0 failure(s), 1 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'. Rating: 5/5 star
args[module]: missing required arguments: path (warning)
avis.yml:31 Task/Handler: Indiquer le contact d'astreinte
PLAY [Annoncer une maintenance] ************************************************
...
TASK [Indiquer le contact d'astreinte] *****************************************
[ERROR]: Task failed: Module failed: missing required arguments: path
...
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "missing required arguments: path"}
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "missing required arguments: path"}
PLAY RECAP *********************************************************************
web1.lab                   : ok=4    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

ansible-lint saw the mistake, but as a **warning**: it exits with `0`, and
the playbook starts, then fails on both servers. Do not trust the words
`fatal`, `Passed` or `Failed` in the output: `(warning)` and the return code
tell whether the command stops.

Create a `.ansible-lint` file in `essai/`, next to the playbook. It starts with
the line `---`. Add **one setting at a time**, and after each one run the
chained command again. The values are in the lesson.

1. The strictest ansible-lint profile (key `profile`).
2. Enabling the `args` rule, the one that checks module arguments (key
   `enable_list`, a list).
3. No rule left as a mere warning (key `warn_list`, an empty list).

> ⚠️ A key without a value makes the file rejected. With `enable_list:` and
> nothing under it, ansible-lint exits with `3`:
> `$.enable_list None is not of type 'array'`.

At each step, note what ansible-lint reports and whether the playbook starts.
To read ansible-lint's code, run `ansible-lint avis.yml` alone, then
`echo $?`. After the chained command, `echo $?` gives the code of the last
command run: `2` when the playbook starts and fails.

<details><summary>Answer</summary>

| Setting | What ansible-lint reports | Code of ansible-lint alone | Does the playbook start? |
| --- | --- | --- | --- |
| no file | `args[module]: missing required arguments: path (warning)` | `0` | yes, and it fails |
| `profile: production` alone | nothing: the finding is gone | `0` | yes, and it fails |
| with `enable_list` and `args` | the same warning | `0` | yes, and it fails |
| with `warn_list: []` on top | `args[module]: missing required arguments: path` | `2` | **no** |

With `warn_list: []`, the output ends with:

```text
Failed: 1 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed. Rating: 5/5 star
args[module]: missing required arguments: path
avis.yml:31 Task/Handler: Indiquer le contact d'astreinte
```

No `PLAY` line: the playbook did not start. The `args` rule is marked
experimental: by default it stays a warning, and the `production` profile
alone does not enable it.

</details>

Fix `pth:` into `path:`, then run the chained command again and run the
playbook a second time.

<details><summary>Answer</summary>

The check passes, the playbook creates the file on both servers
(`changed=1`), then the second run answers `changed=0`. On the first run of
`lineinfile`, Ansible may print a `[WARNING]` about creating its temporary
folder `/root/.ansible/tmp`: it has no effect here.

The task writes to a separate file, `contact.txt`. In `ce-soir.txt`, the copy
and the added line would undo each other on every run, and `changed=0` would
never come.

</details>

## 📚 Exercise 9: what still gets through

Add this last task at the end of `avis.yml`. `mesage:` is misspelled: the
right argument is `msg:`.

```yaml
    - name: Rappeler l'heure de fin
      ansible.builtin.debug:
        mesage: "Fin prevue a 23 h"
```

**Before running anything**, predict: with your `.ansible-lint`, does the
check block? Then run the chained command, and fix.

<details><summary>Answer</summary>

The check passes, and the playbook starts:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
...
TASK [Rappeler l'heure de fin] *************************************************
[ERROR]: Task failed: Unsupported parameters for (ansible_collections.ansible.builtin.plugins.action.debug) module: mesage. Supported parameters include: msg, var, verbosity.
...
web1.lab                   : ok=5    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=5    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

The `args` rule does not see every module. It flagged `lineinfile`, it says
nothing for `debug`, nor for `copy` with `destination:` instead of `dest:`. A
passing check does not replace a real run.

With `msg:`, the playbook prints the message and ends with `changed=0`.

</details>

## 🚀 Final challenge

The challenge is waiting in [`challenge/README.md`](challenge/README.md).

## 🧹 Cleanup

Remove the notice folder from both servers:

```bash
ansible webservers -b -m ansible.builtin.file -a "path=/srv/avis state=absent"
```

The course leaves nothing on db1.lab: at this point, `dsoxlab check
premiers-pas-ansible-lint` returns `0 / 100`. `dsoxlab clean
premiers-pas-ansible-lint` also removes `essai/` and the challenge work.
