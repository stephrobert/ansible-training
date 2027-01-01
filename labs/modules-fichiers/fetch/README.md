# Lab: the `fetch` module (retrieve files)

> **Standalone lab.** Single prerequisite: the lab VMs answer the Ansible
> ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a VM does not answer, run `mise install && dsoxlab provision` at the root
> of the repository (see the [root README](../../../README.md#installation)).

## Reminder

[**Ansible fetch module**](https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-fetch/)

`ansible.builtin.fetch` goes the opposite way of `copy`: it reads a file on a
managed node and writes it on the control node, the machine that runs
`ansible-playbook`. It is used to collect logs, to back up a configuration
before changing it, or to retrieve a report produced on the servers. It moves
one file per task, never a directory.

## Objectives

By the end of this lab, you will be able to:

1. Read the per-host tree that `fetch` creates by default.
2. Store one file per host with `flat: true` and `inventory_hostname_short`.
3. Predict where a relative `dest:` lands, and anchor it on the inventory.
4. Choose between failing and passing silently when the file is missing.
5. Collect a file only root can read, into a dated folder.
6. Tell `fetch` from `slurp`.

## Setup

`dsoxlab run modules-fichiers-fetch` empties the `collected/` folder at the
root of the repository. Work from the root (`cd $ANSIBLE_TRAINING`) and write
your playbooks in `labs/modules-fichiers/fetch/lab.yml`. Each exercise replaces
the content of that file.

## Exercise 1: the default mode

```yaml
---
- name: Collecter le nom des webservers
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Rapatrier /etc/hostname
      ansible.builtin.fetch:
        src: /etc/hostname
        dest: recolte/
```

You run this playbook from the root of the repository:

```bash
ansible-playbook labs/modules-fichiers/fetch/lab.yml
```

Before running it, write down where you expect the `recolte/` folder to be,
and what it will contain. Run it, then search:

```bash
find . -path '*recolte*' -type f
```

<details><summary>Answer</summary>

The folder is created next to the playbook, not at the root of the
repository:

```text
./labs/modules-fichiers/fetch/recolte/web1.lab/etc/hostname
./labs/modules-fichiers/fetch/recolte/web2.lab/etc/hostname
```

A relative `dest:` starts from the playbook's folder, whatever folder you run
the command from. By default, `fetch` stores each file under
`dest/<host name in the inventory>/<full path of the file>`. Two hosts can
never overwrite each other.

</details>

Run the playbook again. Both tasks answer `ok`: `fetch` compares the checksum
of the remote file with the one of the local copy, and does not transfer an
identical file.

## Exercise 2: one flat file per host

For a single file per host, the tree is heavy. With `flat: true`, `fetch`
writes the file exactly at the path given by `dest:`. Replace the task with
this one:

```yaml
    - name: Rapatrier /etc/hostname à plat
      ansible.builtin.fetch:
        src: /etc/hostname
        dest: recolte/hostname.txt
        flat: true
```

Before running it twice, write down what `recolte/hostname.txt` will contain,
and what the second run will answer. Then check:

```bash
cat labs/modules-fichiers/fetch/recolte/hostname.txt
```

<details><summary>Answer</summary>

The file holds a single name, the one of the last host that wrote it. Both
hosts write to the same path, and each one overwrites the other. For the same
reason, the task never settles: on every run, at least one host answers
`changed`, because the local copy cannot match both remote files at once.
Which one depends on the order in which the hosts write.

Same effect with a `dest:` ending with `/`: `flat: true` then stores the file
under its base name, here `hostname`, for every host.

</details>

Fix `dest:` to get `recolte/web1-hostname.txt` and `recolte/web2-hostname.txt`.
The `inventory_hostname_short` variable gives the host's name in the
inventory, cut at the first dot: `web1` for `web1.lab`.

```yaml
        dest: recolte/???-hostname.txt
```

Run it twice. The second run must answer `ok`.

<details><summary>A solution</summary>

```yaml
        dest: "recolte/{{ inventory_hostname_short }}-hostname.txt"
```

Here the value starts with `recolte/`, so the quotes are not required, but
they are still recommended. They become required as soon as `{{` opens the
value: without them, Ansible rejects the playbook with `YAML parsing failed`.

</details>

## Exercise 3: anchor the destination on the inventory

Collections in this repository go to `collected/`, at the root. You saw that a
relative `dest:` does not lead there: it starts from the playbook's folder.
Writing the absolute path of your machine is no better, it changes from one
workstation to the next.

The `inventory_dir` variable gives the folder of the inventory file. In this
repository, it is `inventory/`, at the root. `{{ inventory_dir }}/../collected/`
therefore always means `collected/` at the root of the repository, wherever
you run the playbook from. Display it:

```bash
ansible web1.lab -m ansible.builtin.debug -a "var=inventory_dir"
```

Write a playbook that fetches `/etc/chrony.conf` from the webservers into
`collected/web1-chrony.conf` and `collected/web2-chrony.conf`, at the root of
the repository:

```yaml
---
- name: Collecter la configuration NTP
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Rapatrier /etc/chrony.conf
      ansible.builtin.fetch:
        src: /etc/chrony.conf
        dest: ???
        flat: true
```

Check:

```bash
ls collected/
```

<details><summary>A solution</summary>

```yaml
        dest: "{{ inventory_dir }}/../collected/{{ inventory_hostname_short }}-chrony.conf"
```

</details>

## Exercise 4: a missing file

Add a task that fetches a file the servers do not have:

```yaml
    - name: Rapatrier une licence
      ansible.builtin.fetch:
        src: /etc/myapp/license.key
        dest: recolte/
```

Before running the playbook, write down what the task will answer.

<details><summary>Answer</summary>

The task fails on both hosts, and the play stops for them:

```text
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "the remote file does not exist, not transferring, ignored"}
```

The message says `ignored`, but the task did fail. The `fail_on_missing`
option defaults to `true`.

</details>

Add `fail_on_missing: false` to the task and run it again. It answers `ok`,
with the same message, and writes nothing. Keep the default for a collection
that must be complete, such as an audit. Keep `false` for optional files, the
ones that only exist on part of the fleet.

## Exercise 5: a root-only file, in a dated folder

`/etc/ssh/sshd_config` can only be read by root (`0600`). The repository's
`ansible.cfg` turns `become` on for every task. Turn it off to see what
happens:

```yaml
---
- name: Audit SSH
  hosts: webservers
  become: false
  gather_facts: false
  tasks:
    - name: Rapatrier sshd_config
      ansible.builtin.fetch:
        src: /etc/ssh/sshd_config
        dest: recolte/
```

The task fails with `File is not readable: /etc/ssh/sshd_config`: `fetch`
reads the file with the connection account, `ansible`, which is not allowed to
read it. Set `become: true` back.

Now store each copy in a folder named after the day,
`collected/audit-<today's date>/`. The date comes from the facts: set
`gather_facts: true`, then write `dest:` with
`ansible_facts['date_time']['date']`. `fetch` creates the missing folders
itself.

```yaml
        dest: "{{ inventory_dir }}/../collected/audit-???/{{ inventory_hostname_short }}-sshd_config"
        flat: true
```

<details><summary>A solution</summary>

```yaml
        dest: "{{ inventory_dir }}/../collected/audit-{{ ansible_facts['date_time']['date'] }}/{{ inventory_hostname_short }}-sshd_config"
```

</details>

You will find the older form `ansible_date_time.date` in many examples.
Replace the variable and run again: ansible-core 2.21 prints
`[DEPRECATION WARNING]: INJECT_FACTS_AS_VARS default to True is deprecated`
and announces its removal for version 2.24. Read facts from `ansible_facts`.

## Exercise 6: `slurp`, read without writing

`ansible.builtin.slurp` reads a remote file and returns it in a variable,
base64-encoded. It writes nothing on the control node. To get the text back,
pass the value to the Jinja filter `b64decode`, which decodes base64.

```yaml
---
- name: Lire un fichier distant
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Lire /etc/hostname
      ansible.builtin.slurp:
        src: /etc/hostname
      register: contenu

    - name: Afficher le contenu
      ansible.builtin.debug:
        msg: "{{ contenu.content | ??? }}"
```

Replace `???` with this filter, then run the playbook. Each host must
display its name.

<details><summary>A solution</summary>

```yaml
        msg: "{{ contenu.content | b64decode }}"
```

</details>

Use `slurp` to test a content inside the playbook, for example to check that
an option is present before acting. Use `fetch` to keep a copy on disk, that
can be compared or attached to a report.

## Cleanup

Remove what the course created: the `recolte/` folder next to the playbook,
and the course's collections in `collected/`.

```bash
rm -r labs/modules-fichiers/fetch/recolte
rm collected/web1-chrony.conf collected/web2-chrony.conf
rm -r collected/audit-*
```

## Key points

- `fetch` goes from the managed node to the control node, one file per task.
- By default, it stores under `dest/<host>/<full path>`: never an overwrite.
- With `flat: true`, put `inventory_hostname_short` in `dest:`, otherwise the
  hosts overwrite each other and at least one host answers `changed` on every
  run.
- A relative `dest:` starts from the playbook's folder. `{{ inventory_dir }}/../`
  anchors it on the root of this repository.
- A missing file makes the task fail. `fail_on_missing: false` lets it pass.
- `fetch` reads with the connection account: `become: true` for a root-only
  file.

## Questions

1. You collect `/var/log/messages` from 50 servers into a dated folder. Which
   `dest:` do you write, and why do you need `become: true`?
2. A file only exists on part of the fleet. Which option do you pick, and how
   will you know afterwards which hosts had it?
3. To check that a line is present in a configuration file on every server,
   `slurp` or `fetch`?

## Final challenge

The brief is in [`challenge/README.md`](challenge/README.md).

## Going further

- For several files, create an archive on the managed node with
  `community.general.archive`, then fetch it with a single `fetch`.
- `ansible.posix.synchronize` copies whole directories with rsync, both ways.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-fichiers/fetch/lab.yml
ansible-lint labs/modules-fichiers/fetch/challenge/solution.yml
```

`Passed: 0 failure(s), 0 warning(s)` means the code follows the default rules:
FQCN, `name:` on every task, file modes as strings.
