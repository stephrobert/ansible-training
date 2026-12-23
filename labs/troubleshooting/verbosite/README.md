# Verbosity levels, callbacks and `no_log`

> 💡 **Landing directly on this lab without the previous ones?**
> Every lab in this repository is **self-contained**. Single prerequisite: the
> 4 lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If not, run `mise install && dsoxlab provision` at the root of the repo (see
> the [root README](../../../README.md#-quick-start) for details).

## 🧠 Reminder

🔗 [**Ansible verbosity: -v / -vv / -vvv / -vvvv**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/troubleshooting/verbosite-vvv/)

Each `v` added to `ansible-playbook` displays more information:

| Option | What it adds |
| --- | --- |
| none | the state of each task (`ok`, `changed`, `failed`); on an error, the `Origin:` lines |
| `-v` | the full result of each task, and the configuration file in use |
| `-vv` | the `task path:` line (file and line) of each task, and the Ansible version |
| `-vvv` | the exact SSH command, and the raw return of the module |
| `-vvvv` | the plugins loaded and the launch options, before the first play |

No level shows the arguments a module receives: that takes
`ANSIBLE_INJECT_INVOCATION=true`, with `-vvv`.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Read an error from its `Origin:` lines, with no option.
2. Pick the verbosity level that answers your question.
3. Display the arguments a module receives.
4. Read a connection error with `-vvv`.
5. Find who enables the `profile_tasks` and `timer` callbacks, and read their
   timings.
6. Display results in YAML.
7. Hide a secret with `no_log: true`, on every task that handles it.

## 🔧 Preparation

The exercises happen in an `essai/` directory of the lab. The lab cleanup
removes it.

```bash
cd $ANSIBLE_TRAINING/labs/troubleshooting/verbosite
mkdir essai
cd essai
```

Every command of the course runs from this directory. The paths shown in the
outputs are shortened to `…/essai/`.

## 📚 Exercise 1: read an error with no option

Create `erreur.yml`:

```yaml
---
- name: Read an error
  hosts: db1.lab
  gather_facts: false
  vars:
    service_name: chronyd
  tasks:
    - name: Display the service
      ansible.builtin.debug:
        msg: "Service: {{ service_nam }}"
```

The variable name is misspelled on the last line. **Before running the
playbook**, predict the line number the error will point to. Then run it, with
no option at all:

```bash
ansible-playbook erreur.yml
```

<details><summary>Answer</summary>

Shortened output:

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'service_nam' is undefined

Task failed.
Origin: …/essai/erreur.yml:8:7
...
<<< caused by >>>

Finalization of task args for 'ansible.builtin.debug' failed.
Origin: …/essai/erreur.yml:9:7
...
<<< caused by >>>

Error while resolving value for 'msg': 'service_nam' is undefined
Origin: …/essai/erreur.yml:10:14

 8     - name: Display the service
 9       ansible.builtin.debug:
10         msg: "Service: {{ service_nam }}"
                ^ column 14
```

Three `Origin:` lines, from the widest to the most precise: the task (line 8),
the module (line 9), then the faulty value (line 10, column 14). The last one
tells you where to fix. The message also names the unknown variable:
`'service_nam' is undefined`.

</details>

Fix the variable name and run again. The task displays
`"msg": "Service: chronyd"`.

## 📚 Exercise 2: find the line of each task with `-vv`

`Origin:` lines only show up on an error. Create `arguments.yml`, which the next
exercises use too:

```yaml
---
- name: See the arguments of a module
  hosts: db1.lab
  gather_facts: false
  vars:
    conf_name: chrony
  tasks:
    - name: Read the configuration file
      ansible.builtin.stat:
        path: "/etc/{{ conf_name }}.conf"
      register: conf

    - name: Display its size
      ansible.builtin.debug:
        msg: "Size: {{ conf.stat.size }}"
```

Run it with `-vv`. Which line shows up under each `TASK`, and which numbers does
it carry?

<details><summary>Answer</summary>

Shortened output:

```text
Using /home/.../ansible-training/ansible.cfg as config file
...
TASK [Read the configuration file] *********************************************
task path: …/essai/arguments.yml:8
...
TASK [Display its size] ********************************************************
task path: …/essai/arguments.yml:13
```

`task path:` gives the file and the line of each task, even when everything
goes well: lines 8 and 13. The `Using … as config file` line shows up as early
as `-v`: it tells which `ansible.cfg` was read.

</details>

## 📚 Exercise 3: see the arguments a module receives

The `stat` task receives a path built with a variable. **Predict** the exact
value of `path` the module receives.

Run `arguments.yml` with `-vvv`, and look for `module_args` in the output:

```bash
ansible-playbook arguments.yml -vvv | grep -c module_args
```

The count is `0`: even with `-vvv`, Ansible does not display the arguments of
the module. Run the same command again with the environment variable
`ANSIBLE_INJECT_INVOCATION=true` in front of it, then read the `module_args`
block of the first task.

<details><summary>Answer</summary>

```bash
ANSIBLE_INJECT_INVOCATION=true ansible-playbook arguments.yml -vvv
```

Shortened output:

```text
ok: [db1.lab] => {
    "changed": false,
    "invocation": {
        "module_args": {
            "checksum_algorithm": "sha1",
            "follow": false,
            "get_attributes": true,
            "get_checksum": true,
            "get_mime": true,
            "get_selinux_context": false,
            "path": "/etc/chrony.conf"
        }
    },
```

The module received `/etc/chrony.conf`: the variable was replaced before
sending. You also see the options you did not write, with their default value.
With `-vv` instead of `-vvv`, the `invocation` block does not show up, even with
the variable.

</details>

## 📚 Exercise 4: read a connection error with `-vvv`

Run a `ping` towards a machine that does not exist. The comma after the name
tells Ansible this is a list of machines, not an inventory file:

```bash
ansible all -i absent.lab, -m ansible.builtin.ping -vvv
```

In the output, find the `ssh` command Ansible ran, then the error `ssh` sent
back.

<details><summary>Answer</summary>

Shortened output:

```text
<absent.lab> ESTABLISH SSH CONNECTION FOR USER: ansible
<absent.lab> SSH: EXEC ssh -o ControlMaster=auto -o ControlPersist=60s ...
<absent.lab> (255, b'', b'ssh: Could not resolve hostname absent.lab: Name or service not known\r\n')
...
absent.lab | UNREACHABLE! => {
    "changed": false,
    "msg": "Task failed: Failed to connect to the host via ssh: ssh: Could not resolve hostname absent.lab: Name or service not known",
    "unreachable": true
}
```

The `SSH: EXEC` line gives the exact command. The next line gives the return
code of `ssh` (255) and its message. Here, the name does not resolve: the
problem is DNS, not the key nor the account. Running `ssh absent.lab` by hand
gives the same error, without Ansible.

</details>

## 📚 Exercise 5: the `profile_tasks` and `timer` callbacks

Run `arguments.yml` with no option, and look at the end of the output.

<details><summary>Answer</summary>

Shortened output:

```text
TASKS RECAP ********************************************************************
...
Read the configuration file --------------------------------------------- 0.22s
Display its size -------------------------------------------------------- 0.02s
PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 0 seconds
```

`TASKS RECAP` comes from the `profile_tasks` callback: it ranks the tasks from
the slowest to the fastest. `PLAYBOOK RECAP` comes from the `timer` callback,
which gives the total duration.

</details>

You did not enable them. **Find who did** with
`ansible-config dump --only-changed`, which lists every changed setting with
where it comes from. Filter its output on `CALLBACKS`.

<details><summary>Answer</summary>

```bash
ansible-config dump --only-changed | grep CALLBACKS
```

```text
CALLBACKS_ENABLED(/home/.../ansible-training/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
```

It is the `callbacks_enabled` line of the repository's `ansible.cfg`.

</details>

The `ANSIBLE_CALLBACKS_ENABLED` variable replaces this setting for one command.
Run `arguments.yml` again with `ANSIBLE_CALLBACKS_ENABLED=ansible.posix.timer`
in front of the command. **Predict** which of the two recaps disappears.

<details><summary>Answer</summary>

`TASKS RECAP` disappears, and so does the time shown under each `TASK`:
`profile_tasks` is no longer loaded. `PLAYBOOK RECAP` stays. Do not give this
variable an empty value: ansible-core 2.21.7 then stops on
`A non-empty plugin name is required.`

</details>

## 📚 Exercise 6: display results in YAML

Create `lignes.yml`:

```yaml
---
- name: Read a long output
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: List two files
      ansible.builtin.command: ls /etc/hostname /etc/chrony.conf
      register: listing
      changed_when: false

    - name: Display the lines
      ansible.builtin.debug:
        var: listing.stdout_lines
```

Run it with `-v`: the result of `command` fits on a single line, in JSON. The
format changes with `callback_result_format = yaml` in the `[defaults]` section
of an `ansible.cfg`, or for one command with the
`ANSIBLE_CALLBACK_RESULT_FORMAT=yaml` variable. Run it again with `-v` and this
variable.

In the result of `command`, what is `stdout_lines`? Is the
`listing.stdout_lines` variable empty for all that?

<details><summary>Answer</summary>

Shortened output:

```text
ok: [db1.lab] =>
    changed: false
    ...
    stdout: |-
        /etc/chrony.conf
        /etc/hostname
    stdout_lines: <omitted>
TASK [Display the lines] *******************************************************
ok: [db1.lab] =>
    listing.stdout_lines:
    - /etc/chrony.conf
    - /etc/hostname
```

In YAML, `stdout_lines` shows as `<omitted>` so as not to repeat `stdout`. The
variable does hold the list: the `debug` task displays it.

</details>

## 📚 Exercise 7: hide a secret with `no_log`

Create `secret.yml`. The first task already carries `no_log: true`:

```yaml
---
- name: Handle a password
  hosts: db1.lab
  gather_facts: false
  vars:
    password: mdp-exercice-1234
  tasks:
    - name: Read the password
      ansible.builtin.command: echo "{{ password }}"
      register: read_back
      changed_when: false
      no_log: true

    - name: Display what was read
      ansible.builtin.debug:
        var: read_back.stdout
```

**Predict**: with `-v`, does the password show up in the output? Run it to
check.

<details><summary>Answer</summary>

```text
TASK [Read the password] *******************************************************
ok: [db1.lab] => {"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result", "changed": false}
TASK [Display what was read] ***************************************************
ok: [db1.lab] => {
    "read_back.stdout": "mdp-exercice-1234"
}
```

The password shows up, even without `-v`. `no_log: true` hides the result of
its own task, not the variable saved by `register:`. The `debug` task that
displays it has no `no_log`.

</details>

Fix the playbook so that the password no longer shows up, even with `-vvv`.
`no_log:` goes at the task level, next to `name:`, never among the arguments of
the module.

<details><summary>Answer</summary>

Add `no_log: true` to the `debug` task. It then displays:

```text
ok: [db1.lab] => {"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result"}
```

</details>

A secret also leaks through `--diff`. A `copy` task that writes a secret into a
file shows, with `--diff`, the line added to the file, even without `-v`. The
rule is therefore the same for all of them: `no_log: true` on every task that
handles the secret.

## 🔍 Things to remember

- With no option, an error gives its `Origin:` lines: the last one points to the
  faulty value, with its line and column.
- `-v` tells which `ansible.cfg` was read; `-vv` gives the line of each task
  (`task path:`).
- `-vvv` gives the exact SSH command: the first level to try for a connection
  problem.
- The arguments a module receives take `ANSIBLE_INJECT_INVOCATION=true` with
  `-vvv`.
- `ansible-config dump --only-changed` tells where each setting comes from.
- `no_log: true` only hides the result of its own task: put it on every task
  that handles the secret.

## 🤔 Questions to think about

1. A playbook fails with `Permission denied (publickey)`. Which verbosity level
   do you try first, and which line do you read?
2. Why should a CI that publishes its logs be as wary of `--diff` as of `-v`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md): repair a playbook that writes
a token on db1, without any output showing it.

## 🔍 Lint with `ansible-lint`

Before the check, validate your `challenge/solution.yml`:

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/troubleshooting/verbosite/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows its rules.

## 🧹 Cleanup

The course changed nothing on db1: all its tasks only read. The lab cleanup
removes the `essai/` directory and what the challenge set up:

```bash
dsoxlab clean troubleshooting-verbosite
```

## 💡 Going further

- `ANSIBLE_SSH_VERBOSITY=3`, with `-vvv`, makes `ssh` itself talk: its `debug1:`
  lines show up in the output.
- `ANSIBLE_DEBUG=1` turns on the debug mode of ansible-core. The output is very
  large: redirect it to a file.
- `ANSIBLE_KEEP_REMOTE_FILES=1` leaves the modules on the target, to inspect
  the one that fails.
