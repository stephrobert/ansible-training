# authorized_key module: user SSH keys

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. The only prerequisite:
> the lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the root of the
> repository (see the [root README](../../../README.md#installation)).

## 🧠 Reminder

🔗 [**Ansible authorized_key module: user SSH keys**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/utilisateurs/module-authorized-key/)

`ansible.posix.authorized_key` manages an account's `~/.ssh/authorized_keys`
file: it adds a public key, removes one, or enforces the exact list of allowed
keys. A key present in this file lets you log in to that account over SSH with
the matching private key.

The module comes from the `ansible.posix` collection, not from
`ansible.builtin`. The repository installs it with its other collections:

```bash
ansible-galaxy collection list ansible.posix
```

```yaml
- name: <what the task does>
  ansible.posix.authorized_key:
    user: <account>               # the account must already exist
    key: <full public key>        # ssh-ed25519 AAAA... comment
    state: present                # or absent
    key_options: <restrictions>   # optional: from=, command=, no-pty...
    exclusive: true               # optional: keep only these keys
```

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Create an account, give it a key and log in with it.
2. Recognise the permissions that make sshd refuse a key.
3. Restrict a key to a network with `from=`.
4. Reduce a service key to a single command.
5. Enforce the exact list of keys with `exclusive: true`, without wiping
   everything by accident.
6. Give several keys to several accounts in one task with `subelements`.
7. Revoke a key and undo what you set up.

## 🔧 Setup

The exercises run on **web1.lab**, with two accounts, `carla` and `dan`. The
challenge targets db1.lab: you do not touch it during the course.

```bash
cd $ANSIBLE_TRAINING/labs/modules-utilisateurs/authorized-key
mkdir essai
cd essai
```

Create a key pair for carla:

```bash
ssh-keygen -t ed25519 -N '' -f carla -C carla@poste
```

`carla` is the private key, `carla.pub` the public key: that is the one the
module puts on web1. The comment `carla@poste` ends the public key line and
identifies it.

Create three more pairs the same way in `essai/`: `carla2`, `dan` and `robot`,
with the comments `carla2@poste`, `dan@poste` and `robot@poste`.

In this directory, `ansible` and `ansible-playbook` use the repository
configuration: the inventory knows the four machines. This configuration adds
a date line under each `TASK` and a duration summary at the end of the
playbook. The outputs below are shortened: no date lines, no summary, no blank
lines. Keys are also cut after `AAAA`.

## 📚 Exercise 1: an account, a key, a login

Create `cours.yml` in `essai/`:

```yaml
---
- name: Course exercises
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Create the carla and dan accounts
      ansible.builtin.user:
        name: "{{ item }}"
        state: present
      loop:
        - carla
        - dan

    - name: Carla's key
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', 'carla.pub') }}"
        state: present
```

`lookup('file', 'carla.pub')` reads the file on your workstation and hands its
content to the module. The file itself is not copied: only the key line lands
in `authorized_keys`. `become: true` is required, because the module writes in
another account's home directory.

Run it:

```bash
ansible-playbook cours.yml
```

```text
PLAY [Course exercises] ********************************************************
TASK [Create the carla and dan accounts] ***************************************
changed: [web1.lab] => (item=carla)
changed: [web1.lab] => (item=dan)
TASK [Carla's key] *************************************************************
changed: [web1.lab]
PLAY RECAP *********************************************************************
web1.lab                   : ok=2    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Look at what the module created:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "namei -l /home/carla/.ssh/authorized_keys"
```

```text
web1.lab | CHANGED | rc=0 >>
f: /home/carla/.ssh/authorized_keys
dr-xr-xr-x root  root  /
drwxr-xr-x root  root  home
drwx------ carla carla carla
drwx------ carla carla .ssh
-rw------- carla carla authorized_keys
```

`namei -l` shows the permissions and owner of each directory in the path, down
to the file. The `.ssh` directory is `0700` (`drwx------`) and the file `0600`
(`-rw-------`), both owned by carla. The module created them with these
permissions.

Now log in as carla, with her private key:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config -i carla carla@web1.lab hostname
```

```text
Warning: Permanently added '10.10.20.12' (ED25519) to the list of known hosts.
web1.lab
```

`-F` reads the SSH configuration file that dsoxlab generates: it knows the
address of web1.lab. `-i carla` picks the private key. `hostname` is the
command run on web1, which answers `web1.lab`. The `Warning` line comes back
on every login, because this configuration does not keep the fingerprints of
the lab machines: the following outputs leave it out.

**Before running `ansible-playbook cours.yml` again**, predict the `web1.lab`
line of the `PLAY RECAP`.

<details><summary>Answer</summary>

```text
web1.lab                   : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The accounts exist and the key is already in the file: nothing changes.

</details>

## 📚 Exercise 2: the permissions sshd requires

sshd checks the permissions of the key file before reading it. Make carla's
file readable by everyone:

```bash
ansible web1.lab -b -m ansible.builtin.file -a "path=/home/carla/.ssh/authorized_keys mode=0644"
```

**Predict**: does the login from exercise 1 still work? Try it.

<details><summary>Answer</summary>

It works:

```text
web1.lab
```

A file readable by everyone is not a problem: it only holds public keys.

</details>

Now make it writable by the group, with `mode=0664`, and log in again.

```text
carla@10.10.20.12: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

The client does not say why. The reason is in the sshd log, on web1:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "journalctl -u sshd -n 3 -o cat"
```

```text
web1.lab | CHANGED | rc=0 >>
Authentication refused: bad ownership or modes for file /home/carla/.ssh/authorized_keys
Authentication refused: bad ownership or modes for file /home/carla/.ssh/authorized_keys
Connection closed by authenticating user carla 10.10.20.1 port 32922 [preauth]
```

`-n 3` keeps the last three lines, `-o cat` shows only the messages.

A file that other accounts can **modify** is refused: anyone in the group could
add their own key to it. The same rule applies to the `.ssh` directory: `0755`
works, `0775` is refused.

**Predict**: if you run `cours.yml` again, does the module put the file back to
`0600`? Run it, then read the permissions again with the `namei -l` command
from exercise 1.

<details><summary>Answer</summary>

No. The task reports `ok`, and the file stays `-rw-rw-r--`:

```text
TASK [Carla's key] *************************************************************
ok: [web1.lab]
```

The module sets `0700` and `0600` back only when it **writes** the file, that
is when the task reports `changed`: on creation, or when a key is added. An
`ok` task leaves the permissions alone. A file damaged by a `copy` or a manual
`chmod` therefore stays damaged as long as its keys do not change: set it back
to `0600` with the `ansible.builtin.file` command from the start of the
exercise, then check that the login works again.

</details>

## 📚 Exercise 3: restrict a key to a network

`key_options:` adds restrictions at the start of the key line. `from="…"` only
accepts the key from the listed addresses. Create `dan.yml`:

```yaml
---
- name: Dan's restricted key
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Dan's key, limited to one network
      ansible.posix.authorized_key:
        user: dan
        key: "{{ lookup('file', 'dan.pub') }}"
        key_options: 'from="192.0.2.0/24"'
        state: present
```

Run it, then log in as dan with the `dan` key, following the `ssh` command from
exercise 1.

```text
dan@10.10.20.12: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

Read the sshd log as in exercise 2.

```text
web1.lab | CHANGED | rc=0 >>
/home/dan/.ssh/authorized_keys:1: Authentication tried for dan with correct key but not from a permitted host (host=10.10.20.1, ip=10.10.20.1, required=192.0.2.0/24).
error: Refused by key options
Connection closed by authenticating user dan 10.10.20.1 port 39110 [preauth]
```

The key is the right one, but your workstation comes from the address
`10.10.20.1`, outside `192.0.2.0/24`.

Fix `dan.yml` to accept the lab network, `10.10.20.0/24`. **Predict** the
`changed` of the next run, and the number of lines in
`/home/dan/.ssh/authorized_keys` after it. Run it, read the file with `cat`,
then log in again.

<details><summary>Answer</summary>

`changed=1`, and the file keeps **one** line:

```text
from="10.10.20.0/24" ssh-ed25519 AAAA... dan@poste
```

The module recognises the key by its content: it replaces the options of the
existing line instead of adding a second one. The login answers `web1.lab`.

</details>

## 📚 Exercise 4: a key that runs only one command

A monitoring robot must read the load of web1 with the dan account, and
nothing else. These options make it possible:

| Option | Effect |
| --- | --- |
| `command="/path"` | runs this command, whatever the client asks for |
| `no-pty` | refuses a terminal: no interactive session |
| `no-port-forwarding` | refuses tunnels (`ssh -L`, `ssh -R`) |
| `no-X11-forwarding` | refuses X11 display forwarding |
| `no-agent-forwarding` | refuses SSH agent forwarding |

Write `robot.yml`: it puts `robot.pub` in the dan account, with the forced
command `/usr/bin/uptime` and the four other restrictions. The options are
separated by commas, in a single string.

Run it, then ask for `hostname` with the `robot` key:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config -i robot dan@web1.lab hostname
```

**Predict** the answer, then try. Then add `-tt` before `dan@`, which asks for
a terminal.

<details><summary>Answer</summary>

```yaml
---
- name: Dan's service key
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Robot key, forced command
      ansible.posix.authorized_key:
        user: dan
        key: "{{ lookup('file', 'robot.pub') }}"
        key_options: 'command="/usr/bin/uptime",no-pty,no-port-forwarding,no-X11-forwarding,no-agent-forwarding'
        state: present
```

The client asks for `hostname`, sshd runs `uptime`:

```text
 23:53:59 up  1:14,  0 users,  load average: 0.16, 0.03, 0.01
```

With `-tt`, the terminal is refused:

```text
PTY allocation request failed on channel 0
```

The `dan` key of the same account keeps normal access: restrictions apply to
one line, not to the account. Someone who stole the `robot` key could only read
the load of web1.

</details>

## 📚 Exercise 5: enforce the list of keys

`exclusive: true` removes from the file every key the task does not provide.
Create `exclusive.yml`, which wants to leave carla her two keys and only them:

```yaml
---
- name: Exclusive list in a loop
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Two keys for carla, with exclusive
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', item) }}"
        exclusive: true
      loop:
        - carla.pub
        - carla2.pub
```

**Predict** the content of `/home/carla/.ssh/authorized_keys` after one run.
Run it, read the file, then run the playbook again.

<details><summary>Answer</summary>

Only the second key is left:

```text
ssh-ed25519 AAAA... carla2@poste
```

Each loop iteration is a separate task: the second iteration keeps
`carla2.pub` and erases the key set by the first one. The second run still
shows `changed` on both iterations: the task is not idempotent.

```text
changed: [web1.lab] => (item=carla.pub)
changed: [web1.lab] => (item=carla2.pub)
```

</details>

Fix the task: without a loop, give both keys in a single `key:`, one per line.
A YAML `|` block keeps line breaks. The second run must show `changed=0`, and
the file must hold both keys.

<details><summary>Answer</summary>

```yaml
    - name: Carla's two keys, and only those
      ansible.posix.authorized_key:
        user: carla
        key: |
          {{ lookup('file', 'carla.pub') }}
          {{ lookup('file', 'carla2.pub') }}
        exclusive: true
```

</details>

## 📚 Exercise 6: the empty key file

A key read from an empty file is an empty string. With `exclusive: true`, the
module then keeps no key at all. Create an empty file and `vide.yml`:

```bash
touch vide.pub
```

```yaml
---
- name: Exclusive list from a file
  hosts: web1.lab
  become: true
  gather_facts: false
  vars:
    fichier_cle: vide.pub
  tasks:
    - name: Carla's only key
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', fichier_cle) }}"
        exclusive: true
```

First run it with a file that does not exist, overriding the variable on the
command line:

```bash
ansible-playbook vide.yml -e fichier_cle=absent.pub
```

```text
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "Task failed: Finalization of task args for 'ansible.posix.authorized_key' failed: Error while resolving value for 'key': The lookup plugin 'file' failed: Unable to access the file 'absent.pub': File not found. Use -vvvvv to see paths searched."}
```

The `lookup` fails before the module is called: carla's file has not moved.

**Predict** what `ansible-playbook vide.yml` does now, with the empty file. Run
it, then log in as carla with the `carla` key.

<details><summary>Answer</summary>

The task succeeds as `changed`, and carla's file is empty: the login is refused
with both keys. Ansible shows no error. On an admin account, that is access
disappearing on every machine of the play.

</details>

Protect the task: before it, load the key into a variable with
`ansible.builtin.set_fact`, then make the play fail with
`ansible.builtin.assert` if that variable is empty once spaces are removed
(`trim` and `length` filters). The `authorized_key` task then uses the
variable. With `vide.pub`, the play must stop on the `assert`.

Then give carla her two keys back by running the fixed `exclusive.yml` again.

<details><summary>Answer</summary>

```yaml
  tasks:
    - name: Load the key
      ansible.builtin.set_fact:
        cle_carla: "{{ lookup('file', fichier_cle) }}"

    - name: Check that the key is not empty
      ansible.builtin.assert:
        that:
          - cle_carla | trim | length > 0
        fail_msg: "{{ fichier_cle }} is empty: exclusive would erase every key"

    - name: Carla's only key
      ansible.posix.authorized_key:
        user: carla
        key: "{{ cle_carla }}"
        exclusive: true
```

```text
fatal: [web1.lab]: FAILED! => {
    "assertion": "cle_carla | trim | length > 0",
    "changed": false,
    "evaluated_to": false,
    "msg": "vide.pub is empty: exclusive would erase every key"
}
```

The `authorized_key` task does not run.

</details>

## 📚 Exercise 7: several accounts, several keys, one task

Create a `dan2` pair in `essai/`, as in the setup. Then create `equipe.yml`:

```yaml
---
- name: Team keys
  hosts: web1.lab
  become: true
  gather_facts: false
  vars:
    equipe:
      - name: carla
        cles:
          - carla.pub
          - carla2.pub
      - name: dan
        cles:
          - dan2.pub
  tasks:
    - name: Every key of every account
      ansible.posix.authorized_key:
        user: "{{ item.0.name }}"
        key: "{{ lookup('file', item.1) }}"
        state: present
      loop: "{{ equipe | subelements('cles') }}"
      loop_control:
        label: "{{ item.0.name }} {{ item.1 }}"
```

`subelements('cles')` makes one pair per key: `item.0` is the account, `item.1`
the key. `label` shortens the display of each iteration.

**Predict** the status of each of the three iterations, then run the playbook.

<details><summary>Answer</summary>

```text
TASK [Every key of every account] **********************************************
ok: [web1.lab] => (item=carla carla.pub)
ok: [web1.lab] => (item=carla carla2.pub)
changed: [web1.lab] => (item=dan dan2.pub)
```

Carla's two keys are already there since exercise 6. Only `dan2` is new.
Without `exclusive`, the `dan` and `robot` keys stay in dan's file: check it
with `cat`.

</details>

## 📚 Exercise 8: revoke a key, then undo everything

Write `revoquer.yml`, which removes the `carla2` key from the carla account
with `state: absent`. Run it twice, then log in as carla with the `carla2` key,
then with the `carla` key.

<details><summary>Answer</summary>

```yaml
---
- name: Revoke
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Remove carla's second key
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', 'carla2.pub') }}"
        state: absent
```

The first run reports `changed`, the second `ok`. The `carla2` key is refused,
the `carla` key still works: the module finds the line to remove by the
content of the key.

</details>

Finally, write `nettoyage.yml`, which deletes the carla and dan accounts from
web1 with their home directory. Run it **twice**: the second run must show
`changed=0`, with no error.

<details><summary>Answer</summary>

```yaml
---
- name: Put web1 back in its initial state
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Remove carla and dan, with their home directory
      ansible.builtin.user:
        name: "{{ item }}"
        state: absent
        remove: true
        force: true
      loop:
        - carla
        - dan
```

Without `force: true`, a run that closely follows an SSH login fails:

```text
failed: [web1.lab] (item=dan) => {"ansible_loop_var": "item", "changed": false, "item": "dan", "msg": "userdel: user dan is currently used by process 6858\n", "name": "dan", "rc": 8}
```

That process is dan's `systemd --user`, started by his last login, which
survives for a few seconds. `force: true` deletes the account anyway.

</details>

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to set up
three accesses on **db1.lab**: an unrestricted key, a key limited to a network
and without a terminal, and a service key that only runs a script. The keys
already in place must stay.

## 💡 Going further

- `path:` writes the keys to a file other than `~/.ssh/authorized_keys`, when
  sshd is configured to look for them elsewhere.
- `manage_dir: false` leaves the `~/.ssh` directory as it is, for a home
  directory managed by another tool.
- `key:` also accepts a URL, such as `https://github.com/<account>.keys`,
  which lists the public keys of a GitHub account.

## 🔍 Lint with `ansible-lint`

Before running the check, have `ansible-lint` review your solution:

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/modules-utilisateurs/authorized-key/challenge/solution.yml
```

On a clean solution, the last line is:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

## 🧹 Cleanup

`dsoxlab clean modules-utilisateurs-authorized-key` removes what the course and
the challenge set up: the carla and dan accounts on web1, alice's and bob's key
files on db1, and the `essai/` directory.
