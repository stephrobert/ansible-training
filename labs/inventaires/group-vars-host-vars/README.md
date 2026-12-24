# group_vars and host_vars: organizing inventory variables

> 💡 **Starting with this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. One prerequisite: the
> lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the repository
> root (see the [root README](../../../README.md#installation)).

## 🧠 Recap

🔗 [**Ansible inventories: group_vars and host_vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/group-vars-host-vars/)

Ansible loads, on its own, the files stored in two directories next to the
inventory: `group_vars/<group>.yml` for the hosts of a group, and
`host_vars/<host>.yml` for a single host. `group_vars/all.yml` applies to every
host. When a variable is defined at several levels, the most specific one wins:
the host, then the group, then `all`.

The lab ships the inventory `inventory/hosts.yml`, with two groups:
`webservers` (web1.lab, web2.lab) and `dbservers` (db1.lab). It ships no
variable file: you write them.

## 🎯 Objectives

By the end of this lab, you will be able to:

1. Write a variable file for every host, then for a group.
2. Read the value Ansible keeps for a host with `ansible-inventory --host`.
3. Store a group's variables in a directory without losing those of a file.
4. Find out why a `host_vars` file has no effect.

## 🔧 Setup

Go to the lab directory and display the groups of the shipped inventory:

```bash
cd $ANSIBLE_TRAINING/labs/inventaires/group-vars-host-vars
ansible-inventory -i inventory/hosts.yml --graph
```

```text
@all:
  |--@ungrouped:
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
```

The exercises use a `log_level` variable, which the challenge does not ask
for. You will remove all of them at the end of the course.

## 📚 Exercise 1: one value for every host

Create the file `inventory/group_vars/all.yml` (the `group_vars/` directory
does not exist yet):

```yaml
---
log_level: info
```

Ask Ansible which variables it keeps for db1.lab:

```bash
ansible-inventory -i inventory/hosts.yml --host db1.lab
```

```json
{
    "ansible_python_interpreter": "/usr/bin/python3.9",
    "ansible_ssh_common_args": "-F {{ lookup('env', 'HOME') }}/.cache/dsoxlab/ansible-training/ssh_config -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null",
    "ansible_ssh_private_key_file": "{{ inventory_dir }}/../../../ssh/id_ed25519",
    "ansible_user": "ansible",
    "log_level": "info"
}
```

Look at the last line: `log_level` comes from your file. The four `ansible_*`
lines come from the `all: vars:` block of `hosts.yml`. The command merges both
sources and does not say where each value comes from. The `{{ … }}` templates
stay as they are: `ansible-inventory` reads the inventory, it computes nothing.

**Your turn.** Run the same command for web2.lab. Before reading the output,
say which value `log_level` will have. Answer: `info`, as for db1.lab, since
`all` holds every host.

## 📚 Exercise 2: overriding for a group

Create `inventory/group_vars/dbservers.yml`:

```yaml
---
log_level: warning
```

Run `ansible-inventory --host` again for db1.lab, then for web2.lab. The last
lines of both outputs:

```text
db1.lab   →    "log_level": "warning"
web2.lab  →    "log_level": "info"
```

db1.lab is in `dbservers`: the group value comes before the `all` value.
web2.lab is not, it keeps `info`.

An ad hoc command reads the same files. The `debug` module displays a variable
without changing anything on the machine:

```bash
ansible dbservers -i inventory/hosts.yml -m ansible.builtin.debug -a var=log_level
```

```text
db1.lab | SUCCESS => {
    "log_level": "warning"
}
```

## 📚 Exercise 3: a directory next to a file

When a group has many variables, they go in a `group_vars/<group>/`
directory, one file per topic. Add a backup variable in
`inventory/group_vars/dbservers/main.yml`, without touching `dbservers.yml`:

```yaml
---
backup_hour: 2
```

You now have `group_vars/dbservers.yml` **and**
`group_vars/dbservers/main.yml`. Before running the command, say what
`backup_hour` and `log_level` will be for db1.lab.

```bash
ansible-inventory -i inventory/hosts.yml --host db1.lab
```

The last two lines:

```text
    "backup_hour": 2,
    "log_level": "info"
```

`log_level` is back to `info`, the `all` value. As soon as the `dbservers/`
directory exists, Ansible no longer reads the `dbservers.yml` file, and no
message says so, not even with `-vvv`. Pick one form per group.

Fix it by moving the file into the directory:

```bash
mv inventory/group_vars/dbservers.yml inventory/group_vars/dbservers/logs.yml
```

Run `ansible-inventory --host db1.lab` again. You should read
`"backup_hour": 2` and `"log_level": "warning"`: both files of the directory
are read.

## 📚 Exercise 4: a host_vars file with no effect

A colleague wants detailed logs on db1 only. They create
`inventory/host_vars/db1.yml`:

```yaml
---
log_level: error
```

Create this file, then run `ansible-inventory --host db1.lab`. The value read
is still `"log_level": "warning"`, and no message says the file was ignored.

Look for the cause in the `--graph` output (in the setup): what is the host's
name in the inventory? Answer: `db1.lab`. The `host_vars` file name must be
exactly the host's name in the inventory, followed by `.yml`. It is neither
the machine's short name nor its address.

Rename the file with `mv`, writing the command yourself, then check all three
hosts at once:

```bash
ansible all -i inventory/hosts.yml -m ansible.builtin.debug -a var=log_level -f 1
```

```text
web1.lab | SUCCESS => {
    "log_level": "info"
}
web2.lab | SUCCESS => {
    "log_level": "info"
}
db1.lab | SUCCESS => {
    "log_level": "error"
}
```

`-f 1` handles hosts one at a time: the output keeps the inventory order. All
three levels show: `all` for web1 and web2, the host for db1. The `dbservers`
group value still exists, but the host value comes first.

## 🧹 Cleanup

Remove the two directories you created:

```bash
rm -r inventory/group_vars inventory/host_vars
ls inventory
```

```text
hosts.yml
```

The `inventory/` directory is back to its starting state. `dsoxlab check`
returns 0: nothing of the challenge is done.

## 🎯 Challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to
spread the application port over the three levels, then to prove the value
kept on each machine with a playbook.
