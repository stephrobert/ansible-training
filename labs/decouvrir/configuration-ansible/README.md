# Lab 03a — Ansible configuration (`ansible.cfg`, precedence, critical options)

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If it fails, run `mise install && dsoxlab provision` at the repo root (see
> [root README](../../../README.md#-démarrage-rapide) for the details).

## 🧠 Recap

🔗 [**Ansible configuration: ansible.cfg, precedence, critical options**](https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/ansible-config-fichier/)

The **`ansible.cfg`** file holds the settings of an Ansible project: which inventory to use, the SSH account, how many machines are handled at the same time (`forks`), the display. Without it, Ansible applies its default values, and you have to repeat the same options on every command.

Several `ansible.cfg` files can exist on the same node. Ansible reads **only one** of them, without merging. This lab teaches you to write yours and to check that it is the one being read.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Understand** the loading precedence of `ansible.cfg` (`ANSIBLE_CONFIG` env > `./ansible.cfg` > `~/.ansible.cfg` > `/etc/ansible/ansible.cfg`).
2. **Create** a project `ansible.cfg` with the essential options (`inventory`, `remote_user`, `host_key_checking`, `forks`, `roles_path`, `collections_path`).
3. **Check** the active config with **`ansible-config dump --only-changed --type all`**.
4. **Override** an option via an **environment variable** (`ANSIBLE_FORKS=20`).
5. **Enable** a callback (`ansible.posix.profile_tasks`) without touching a playbook.
6. **Run** a task on your own node and drop its result on a server.
7. **Distinguish** `[defaults]` vs `[ssh_connection]` vs `[privilege_escalation]` options.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible all -m ansible.builtin.ping
```

## ⚙️ Target tree

```text
labs/decouvrir/configuration-ansible/
├── README.md                       ← this file (guided tutorial)
├── ansible.cfg                     ← (to create in exercise 2)
└── challenge/
    ├── README.md                   ← challenge instructions
    └── tests/
        └── test_functional.py      ← tests run by dsoxlab check
```

You write `ansible.cfg`, `lab.yml` and `challenge/solution.yml` yourself.

## 📚 Exercise 1 — Precedence of `ansible.cfg` files

Ansible looks for its configuration file in **this order** (first found wins):

| Priority | Source | When to use it |
|----------|--------|------------------|
| 1 (max) | **`$ANSIBLE_CONFIG`** | Point to a custom file (CI, test) |
| 2 | **`./ansible.cfg`** in the current directory | **Recommended for a project** |
| 3 | **`~/.ansible.cfg`** | Global user preferences |
| 4 (min) | **`/etc/ansible/ansible.cfg`** | System config (rare) |

Check which file Ansible currently uses:

```bash
ansible --version | grep "config file"
```

🔍 **Observation**: if you run Ansible from a folder that contains an `ansible.cfg`, **that is the one used**, unless the `ANSIBLE_CONFIG` variable points to another one. The usual practice is to put the project `ansible.cfg` at the **repo root**.

## 📚 Exercise 2 — Create a project `ansible.cfg`

Create `labs/decouvrir/configuration-ansible/ansible.cfg`:

```ini
[defaults]
inventory = ../../../inventory/hosts.yml
remote_user = ansible
host_key_checking = False
forks = 20
gathering = smart
fact_caching = jsonfile
fact_caching_connection = /tmp/ansible-fact-cache
fact_caching_timeout = 7200
callback_result_format = yaml
callbacks_enabled = ansible.posix.profile_tasks, ansible.posix.timer
retry_files_enabled = False
deprecation_warnings = False
roles_path = ./roles:~/.ansible/roles
collections_path = ./collections:~/.ansible/collections

[privilege_escalation]
become = True
become_method = sudo
become_user = root
become_ask_pass = False

[ssh_connection]
pipelining = True
ssh_args = -C -o ControlMaster=auto -o ControlPersist=60s
```

Move to the lab folder and look at which file is read:

```bash
cd labs/decouvrir/configuration-ansible/
ansible --version | grep "config file"
```

If the path shown is the one at the **repo root**, the `ANSIBLE_CONFIG` variable is set. This is the case when you use `mise`: the repo sets it for you. It comes before the file in the current folder. Unset it, then check again:

```bash
unset ANSIBLE_CONFIG
ansible --version | grep "config file"
# → config file = .../labs/decouvrir/configuration-ansible/ansible.cfg
```

`mise` sets the variable again as soon as you change folder. Stay in the lab folder for the next exercises, or run `unset ANSIBLE_CONFIG` again when you come back.

🔍 **Observation**: a correct `ansible.cfg` can have **no effect at all**, because another one comes first. Always check the `config file` line.

The file has three sections: **`[defaults]`** (general behavior), **`[privilege_escalation]`** (sudo) and **`[ssh_connection]`** (SSH connection). An option written in the wrong section is ignored.

## 📚 Exercise 3 — Inspect the active config

```bash
ansible-config dump --only-changed
```

Extract of the output:

```text
CACHE_PLUGIN(/.../configuration-ansible/ansible.cfg) = jsonfile
CALLBACKS_ENABLED(/.../configuration-ansible/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
CONFIG_FILE() = /.../configuration-ansible/ansible.cfg
DEFAULT_BECOME(/.../configuration-ansible/ansible.cfg) = True
DEFAULT_FORKS(/.../configuration-ansible/ansible.cfg) = 20
DEFAULT_GATHERING(/.../configuration-ansible/ansible.cfg) = smart
DEFAULT_REMOTE_USER(/.../configuration-ansible/ansible.cfg) = ansible
HOST_KEY_CHECKING(/.../configuration-ansible/ansible.cfg) = False
```

🔍 **Observation**: each line gives the option, **where its value comes from** (in parentheses), then the value. **`--only-changed`** keeps the options that are **set somewhere**: in a file or in an environment variable. It does not compare with the default value.

**Your turn.** Replace `forks = 20` with `forks = 5`, which is Ansible's default value. Before running the command again, say whether the `DEFAULT_FORKS` line will disappear. It stays, with the value 5. Put `forks = 20` back.

Plugin options, such as the display format, do not appear in this output. Add `--type all` and look for `result_format`:

```bash
ansible-config dump --only-changed --type all | grep result_format
```

Finally, make a typo in an option name, for example `forkz = 20`, then run:

```bash
ansible-config validate --type all
```

Ansible reports the unknown key. Without this command, it ignores it silently. Fix the typo and run it again: the message becomes `All configurations seem valid!`. Keep `--type all`: without it, the command also rejects correct settings, such as `callback_result_format` or the `[ssh_connection]` section, which belong to plugins.

## 📚 Exercise 4 — Override an option via an env variable

```bash
# Without override: forks = 20 (defined in ansible.cfg)
ansible-config dump --only-changed | grep FORKS

# With override: forks = 50 for this command
ANSIBLE_FORKS=50 ansible-config dump --only-changed | grep FORKS
# → DEFAULT_FORKS(env: ANSIBLE_FORKS) = 50
```

🔍 **Observation**: the **env variable** has a **higher precedence** than the `ansible.cfg` file. Handy to **override on the spot** without modifying the file (CI, debug, ad-hoc test). The output of `ansible-config dump` shows the **source** in parentheses: `env: ANSIBLE_FORKS`, or the path of the file.

## 📚 Exercise 5 — Enable a callback (`profile_tasks`)

Create `lab.yml` in the lab folder:

```yaml
---
- name: Measure tasks
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Wait for one second
      ansible.builtin.command: sleep 1
      changed_when: false
    - name: Wait for half a second
      ansible.builtin.command: sleep 0.5
      changed_when: false
    - name: Answer
      ansible.builtin.ping:
```

Run it:

```bash
ansible-playbook lab.yml
```

At the end, the `TASKS RECAP` part ranks the tasks from the slowest to the fastest:

```text
Wait for one second ----------------------------------------------------- 1.25s
Wait for half a second -------------------------------------------------- 0.73s
Answer ------------------------------------------------------------------ 0.25s
```

🔍 **Observation**: the playbook did not change. The **`callbacks_enabled`** line of your `ansible.cfg` is enough to measure each task. A callback is a plugin that reacts to what Ansible does, here to time it.

## 📚 Exercise 6 — What `roles_path` is for

A role is a folder of reusable tasks. Create one, and a playbook stored in another folder:

```bash
mkdir -p roles/check_disk/tasks
mkdir playbooks
```

File `roles/check_disk/tasks/main.yml`:

```yaml
---
- name: Measure disk space
  ansible.builtin.command: df -h /
  register: disque
  changed_when: false

- name: Show disk space
  ansible.builtin.debug:
    var: disque.stdout_lines
```

File `playbooks/disque.yml`:

```yaml
---
- name: Check the disk
  hosts: db1.lab
  gather_facts: false
  roles:
    - check_disk
```

Run it:

```bash
ansible-playbook playbooks/disque.yml
```

The role is found. **Your turn.** Put a `#` in front of the `roles_path` line of your `ansible.cfg` and run it again. Ansible fails with `the role 'check_disk' was not found in`, followed by the folders it searched. Read this list, then remove the `#`.

🔍 **Observation**: Ansible always searches the `roles/` folder located **next to the playbook**. Then it follows `roles_path`, whose default is `~/.ansible/roles`, `/usr/share/ansible/roles` then `/etc/ansible/roles`. Here the playbook is in `playbooks/` and the role is elsewhere: `roles_path` is needed to connect them. A relative path in `ansible.cfg` starts from the folder of that file.

## 📚 Exercise 7 — Read on your node, write on the server

A task runs on the machines listed in `hosts:`. Sometimes you want to read a piece of information **on your own node** and drop it on a server. Replace the contents of `lab.yml`:

```yaml
---
- name: Keep the machine name
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Read the machine name
      ansible.builtin.command: hostname
      register: machine
      changed_when: false

    - name: Show the name
      ansible.builtin.debug:
        msg: "{{ machine.stdout }}"
```

Run it: the name shown is the one of db1.

**Step 1.** Add two lines to the first task, at the same level as `register:`:

```yaml
      delegate_to: localhost
      become: false
```

Run it again: the name shown is now the one of **your own node**. `delegate_to: localhost` sends the task there. `become: false` avoids asking for `sudo` on your node: your `ansible.cfg` enables it everywhere.

**Step 2.** Replace the `hostname` command with `printenv COULEUR`, and add to the same task:

```yaml
      environment:
        COULEUR: bleu
```

Run it again: the command prints `bleu`. `environment:` sets an environment variable for the task. Placed at play level, next to `hosts:`, it applies to all its tasks. It is also how you give `ANSIBLE_CONFIG` to a command run by a playbook.

**Step 3.** Replace the command with `pwd` and run it again. The folder shown is the one **of the playbook**, not the one you launched the command from. Move `lab.yml` to `playbooks/`, run it, then move it back: the folder shown changes with it.

**Step 4.** Put `hostname` back. Replace the display task with an `ansible.builtin.copy` task that writes this name to `/tmp/lab03a-machine.txt` on db1.lab. Instead of `src:`, use `content:`, which takes a text directly:

```yaml
        content: "{{ machine.stdout }}\n"
```

Add `dest:`, `owner:` and `mode:` yourself, then check:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lab03a-machine.txt"
```

🔍 **Observation**: the first task ran on your node, the second on db1.lab, and `register:` carried the result. Run the playbook a second time: nothing changes. Without `changed_when: false`, the read-only command would count as a change on every run.

## 🧹 Clean up the exercises

```bash
cd $ANSIBLE_TRAINING/labs/decouvrir/configuration-ansible
rm lab.yml roles/check_disk/tasks/main.yml playbooks/disque.yml
rmdir roles/check_disk/tasks roles/check_disk roles playbooks
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/lab03a-machine.txt state=absent"
```

Keep `ansible.cfg`: the challenge uses it.

## 🔍 Observations to note

- **Only one file is read**, the first one found: `ANSIBLE_CONFIG` > `./ansible.cfg` > `~/.ansible.cfg` > `/etc/ansible/ansible.cfg`.
- **3 main sections**: `[defaults]`, `[privilege_escalation]`, `[ssh_connection]`.
- **`ansible-config dump --only-changed --type all`** shows what is set, and by which file or variable.
- **`ansible-config validate --type all`** reports unknown option names.
- **Env variables**: `ANSIBLE_FORKS`, `ANSIBLE_HOST_KEY_CHECKING`, etc. override the file.
- **Callbacks** enabled via `callbacks_enabled = ansible.posix.profile_tasks, ...`.
- **`roles_path`** is useful when the roles are not next to the playbook.
- **`delegate_to: localhost`** runs a task on your node, from the playbook folder.

## 🤔 Reflection questions

1. What happens if **two** `ansible.cfg` exist: one in `./` and one in `~/.ansible.cfg`?
2. Why is `host_key_checking = False` **acceptable in a lab** but **dangerous in production**?
3. Which `[ssh_connection]` option is **incompatible** with `Defaults requiretty` in `/etc/sudoers`?
4. How do you **disable** a callback temporarily without modifying `ansible.cfg`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md): create an `ansible.cfg` that enables `profile_tasks`, forces `forks=20`, and drop a proof file that contains the result of `ansible-config dump --only-changed --type all`.

## 💡 Going further

- **Lab 91**: advanced performance tuning (pipelining, ControlPersist).
- **`ansible-config view`**: displays the content of the `ansible.cfg` being read.
- **`ansible-config init --disabled > ansible.cfg`**: generates an empty config file with **all** the options documented.
- **Exhaustive env variables**: see `ansible-config list` for the complete list.

## 🔍 Linting with `ansible-lint`

```bash
ansible-lint --profile production labs/decouvrir/configuration-ansible/challenge/solution.yml
```

> 💡 **Tip**: `ansible-lint` does not check the content of `ansible.cfg`. To check it: `ansible-config validate --type all`.
