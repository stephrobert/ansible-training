# Lab 71: consume a role with `roles:`, `import_role` and `include_role`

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
> [root README](../../../README.md#installation) for the details).

## 🧠 Recap

🔗 [**Consuming an Ansible role**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/consommer-role/) (in French)

A play can call a role in three ways. They do not differ in what the role does,
but in when Ansible loads it:

| Form | Where it is written | When the role is loaded |
| --- | --- | --- |
| `roles:` | at play level | when the playbook is read, before any task |
| `import_role:` | in `tasks:` | when the playbook is read |
| `include_role:` | in `tasks:` | at run time, when the task is reached |

A role loaded when the playbook is read has its tasks copied into the play. A
`when:` or `tags:` set on the call is then copied onto **each** of its tasks,
and the `when:` is evaluated task by task, at run time. An included role is
only loaded if its `when:` is true.

The course works on **web1.lab**. The challenge targets **db1.lab**: do not
touch it during the course.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Call a role with `roles:`, and place its tasks relative to `pre_tasks`,
   `tasks` and `post_tasks`.
2. Call another entry point of the role with `tasks_from:`.
3. Predict what `--list-tasks` shows for each form.
4. Tell which role variables remain visible in the play after the call.
5. Choose `include_role` when the role is conditional, looped, or missing on
   some machines.

## 🔧 Setup

Start the lab. The session opens on your workstation, at the repo root:

```bash
dsoxlab run roles-consommer-role
```

Check that web1 answers:

```bash
ansible web1.lab -m ansible.builtin.ping
```

The lab ships the `roles/webserver` role. It has two entry points:

- `tasks/main.yml` installs and configures nginx;
- `tasks/stamp.yml` writes `/tmp/consommer-<name>.txt`, where `<name>` comes
  from the `webserver_invocation` variable. The file proves the call happened.

Write your course playbooks in `labs/roles/consommer-role/`, next to the
`roles/` directory. Ansible looks for roles in the `roles/` directory next to
the playbook: nothing to configure for it to find `webserver`.

## 📚 Exercise 1: `roles:` and execution order

Create `labs/roles/consommer-role/cours-ordre.yml` and fill in the `???`: the
`webserver` role, listening on port 8008.

```yaml
---
- name: Execution order
  hosts: web1.lab
  become: true
  gather_facts: false
  pre_tasks:
    - name: Message pre_tasks
      ansible.builtin.debug:
        msg: "pre_tasks"
  roles:
    - role: ???
      vars:
        webserver_listen_port: ???
  tasks:
    - name: Message tasks
      ansible.builtin.debug:
        msg: "tasks"
  post_tasks:
    - name: Message post_tasks
      ansible.builtin.debug:
        msg: "post_tasks"
```

**Your turn**: before running it, write down the order of the three messages,
the role's tasks and the `Restart nginx` handler. Then run:

```bash
ansible-playbook labs/roles/consommer-role/cours-ordre.yml
```

Output excerpt (the `ok:` and `changed:` lines are removed; the role's task
names are in French):

```text
TASK [Message pre_tasks] *******************************************************
TASK [webserver : Installer le paquet nginx] ***********************************
TASK [webserver : Supprimer la conf par défaut conflictuelle] ******************
TASK [webserver : Déployer nginx.conf depuis le template (utilise les variables)] ***
TASK [webserver : Déployer la page d'accueil personnalisée] ********************
TASK [webserver : Ouvrir le port HTTP custom dans firewalld] *******************
TASK [webserver : Démarrer et activer nginx] ***********************************
TASK [Message tasks] ***********************************************************
RUNNING HANDLER [webserver : Restart nginx] ************************************
TASK [Message post_tasks] ******************************************************
```

The role's tasks run between `pre_tasks` and `tasks`. The handler notified by
the role does not run right after the role: it waits for the end of `tasks`,
and runs before `post_tasks`.

Check that nginx answers on the requested port:

```bash
curl http://web1.lab:8008/
```

```text
<h1>Hello from web1.lab</h1>
```

## 📚 Exercise 2: a `when:` on a `roles:` entry

You sometimes read that a role called through `roles:` cannot be conditional.
Check it. Add a `when: false` line under `role:`, at the same level as `vars:`:

```yaml
  roles:
    - role: webserver
      vars:
        webserver_listen_port: 8008
      when: false
```

Also remove `pre_tasks`, `tasks` and `post_tasks`, to keep only the role.
**Your turn**: will the playbook be rejected, ignore the role as a whole, or go
through each task of the role? Run it to find out.

```bash
ansible-playbook labs/roles/consommer-role/cours-ordre.yml
```

```text
web1.lab                   : ok=0    changed=0    unreachable=0    failed=0    skipped=6    rescued=0    ignored=0
```

The `when:` is accepted. It is copied onto the 6 tasks of the role, each of
which is evaluated then skipped: `skipped=6`. The role was loaded.

## 📚 Exercise 3: `tasks_from` and `--list-tasks`

A role can have several task files. `tasks_from:` picks which one runs instead
of `main.yml`. It takes the file name **without** `.yml`.

Create `labs/roles/consommer-role/cours-formes.yml` and fill in the `???` so
that both calls run `tasks/stamp.yml`:

```yaml
---
- name: Two forms
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Import the stamp
      ansible.builtin.import_role:
        name: webserver
        tasks_from: ???
      vars:
        webserver_invocation: cours-import

    - name: Include the stamp
      ansible.builtin.include_role:
        name: webserver
        tasks_from: ???
      vars:
        webserver_invocation: cours-include
```

`--list-tasks` shows the tasks the playbook will run, without running anything.
**Your turn**: before running the command, write down the two lines you expect
under `tasks:`.

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml --list-tasks
```

```text
    tasks:
      webserver : Tracer l'invocation du rôle	TAGS: []
      Include the stamp	TAGS: []
```

The import is already replaced by the role's task: Ansible read it while
loading the playbook. The include is still just a task: its content will only
be known at run time. Now run the playbook, then read both stamps:

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml
ansible web1.lab -m ansible.builtin.command -a "cat /tmp/consommer-cours-import.txt /tmp/consommer-cours-include.txt"
```

```text
webserver consommé via cours-import
webserver consommé via cours-include
```

## 📚 Exercise 4: the role's variables, after the call

The role sets `webserver_listen_port: 80` in `defaults/main.yml`. Add a task at
the end of `cours-formes.yml` that shows this variable as seen from the play:

```yaml
    - name: Port seen by the play
      ansible.builtin.debug:
        msg: "{{ webserver_listen_port | default('invisible') }}"
```

The `default('invisible')` filter prints `invisible` when the variable does not
exist for the play.

**Your turn**: predict the message in two cases. First with both calls, then
with the "Import the stamp" task commented out (a `#` at the start of each of
its lines) to keep only the include. Run the playbook after each change.

```text
With the import:             "msg": 80
With the include only:       "msg": "invisible"
```

An imported role exposes its default variables to the rest of the play. An
included role keeps them to itself. The `public: true` option of
`include_role` changes this behaviour.

## 📚 Exercise 5: what only `include_role` allows

Create `labs/roles/consommer-role/cours-absent.yml`. It calls a role that does
not exist, under a false condition:

```yaml
---
- name: Missing role
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Start message
      ansible.builtin.debug:
        msg: "the play started"

    - name: Include a role that does not exist
      ansible.builtin.include_role:
        name: inexistant
      when: false
```

Run it, then replace `include_role` with `import_role` and run it again.
**Your turn**: before each run, say whether the "the play started" message will
show.

```bash
ansible-playbook labs/roles/consommer-role/cours-absent.yml
```

With `include_role`, the message shows and the task is skipped
(`ok=1 skipped=1`). With `import_role`, nothing starts:

```text
[ERROR]: The role 'inexistant' was not found in: …/labs/roles/consommer-role/roles:~/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:…
```

The `when: false` does not prevent the import: the role is looked up when the
playbook is read, before any condition. For a role installed only on some
control nodes, or that must only be loaded in some cases, you need
`include_role`.

Loops show the same gap. In `cours-formes.yml`, add `loop:` on an include:

```yaml
    - name: Include the stamp for each name
      ansible.builtin.include_role:
        name: webserver
        tasks_from: stamp
      vars:
        webserver_invocation: "{{ item }}"
      loop:
        - boucle-a
        - boucle-b
```

Run it: two files, `/tmp/consommer-boucle-a.txt` and
`/tmp/consommer-boucle-b.txt`, appear. Then replace `include_role` with
`import_role` in that task, and run again:

```text
[ERROR]: You cannot use loops on 'import_role' statements. You should use 'include_role' instead.
```

## 📚 Exercise 6: `tags:` on an import and on an include

In `cours-formes.yml`, delete the loop task and uncomment "Import the stamp".
Add `tags: trace` to "Import the stamp" and to "Include the stamp", at the same
level as `vars:`.

**Your turn**: with `--tags trace`, Ansible only runs the tasks that carry this
tag. Will both `Tracer l'invocation du rôle` tasks run?

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml --tags trace
```

```text
TASK [webserver : Tracer l'invocation du rôle] *********************************
TASK [Include the stamp] *******************************************************
included: webserver for web1.lab
```

The import's tag was copied onto the role's task, which runs. The include's tag
only applies to the include itself: the role is included, but its task does not
carry the tag and does not run. To tag the tasks of an included role,
`include_role` has the `apply:` option.

## 🧹 Clean up

Remove what the course left on web1. The `nginx` package pulls in two others,
`nginx-core`, which holds the service, and `nginx-filesystem`: remove all
three.

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8008/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/consommer-cours-*.txt /tmp/consommer-boucle-*.txt"
rm labs/roles/consommer-role/cours-ordre.yml labs/roles/consommer-role/cours-formes.yml labs/roles/consommer-role/cours-absent.yml
git status --short
```

`git status --short` must print nothing.

## 🔍 Key takeaways

- **`roles:`** is the default form, for a role the play always applies. A
  `when:` is allowed there, copied onto each task.
- **`import_role:`** places the role among the tasks. Its tags and conditions
  are copied onto each task, and its default variables remain visible in the
  play.
- **`include_role:`** loads the role at run time. It is the form you need for a
  loop, for a role missing on some machines, or to avoid loading the role when
  the condition is false.

## 🤔 Reflection questions

1. You have three roles, `webserver`, `database` and `cache`. The play must run
   the one named by the `app_role` variable. Which form do you use, and why not
   `roles:`?
2. You want to run only the `firewall` role with `--tags firewall`. With which
   form does the tag reach the role's tasks without any extra option?
3. This play must run on control nodes where the `monitoring` role is not
   always installed. What happens when it is missing, and what must change?

   ```yaml
   - name: Add monitoring
     ansible.builtin.import_role:
       name: monitoring
     when: monitoring_enabled | bool
   ```

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`apply:`** on `include_role`: give `tags:` or `become:` to the tasks of
  the included role.
- **`public: true`** on `include_role`: make the role's variables visible in
  the play after the include.
