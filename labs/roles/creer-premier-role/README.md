# Create your first Ansible role

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```

## 🧠 Recap

🔗 [**Create your first Ansible role**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/creer-premier-role/) (in French)

The lesson introduces the role: a folder with a fixed layout that groups
tasks, default variables, handlers and an identity card. This course first
has you run a provided role, then create your own with
`ansible-galaxy role init`, fill it in and call it.

The course works on **web1.lab**, with a `motd` role that sets the server's
login message. The challenge will ask you for another role, on **db1.lab**:
leave it alone during the course.

## 🔧 Setup

Start the lab. The session opens on your workstation, at the root of the
repository:

```bash
dsoxlab run roles-creer-premier-role
```

Check that web1 answers:

```bash
ansible web1.lab -m ansible.builtin.ping
```

If a previous lab or my video on roles left Apache on web1, it holds port 80
and nginx will not start in exercise 1. Stop it:

```bash
ansible web1.lab -b -m ansible.builtin.systemd_service -a "name=httpd state=stopped"
```

If web1 has no Apache, the command answers `Could not find the requested
service httpd`: there is nothing to stop, move on.

## 📚 Exercise 1: run a provided role

The lab ships a `webserver` role and a playbook that calls it. List the
role's content:

```bash
find labs/roles/creer-premier-role/roles/webserver
```

Open `labs/roles/creer-premier-role/playbook.yml`: it holds no task, only
`roles: - role: webserver`. Ansible finds the role in the `roles/` folder next
to the playbook.

**Your turn**: open `roles/webserver/tasks/main.yml`, count its tasks and
predict the `PLAY RECAP` line. Then run:

```bash
ansible-playbook labs/roles/creer-premier-role/playbook.yml
```

```text
TASK [webserver : Installer nginx] *********************************************
changed: [web1.lab]

TASK [webserver : Démarrer et activer nginx] ***********************************
changed: [web1.lab]

TASK [webserver : Ouvrir le service HTTP dans firewalld] ***********************
changed: [web1.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=3    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Each task carries the `webserver :` prefix: in a play with several roles, you
know where each line comes from.

The `TASK [Gathering Facts]` banner does not always show. The repository keeps
facts in a cache for two hours: while they are cached, Ansible does not gather
them. With `--flush-cache`, it gathers them again and the banner comes back.

Check the served page:

```bash
curl -s http://web1.lab/ | grep '<title>'
```

```text
		<title>Test Page for the HTTP Server on AlmaLinux</title>
```

This is the test page AlmaLinux ships with nginx.

**Your turn**: run the same playbook again and predict the `PLAY RECAP`. You
should get `changed=0`: the role is idempotent.

## 📚 Exercise 2: generate a role

Create a scratch folder and generate a `motd` role in it:

```bash
mkdir ~/essai-roles
ansible-galaxy role init --init-path ~/essai-roles/roles motd
```

```text
- Role motd was created successfully
```

**Your turn**: predict the folders created, then check:

```bash
ls ~/essai-roles/roles/motd
```

```text
defaults  files  handlers  meta  README.md  tasks  templates  tests  vars
```

Eight folders and a `README.md`. The generated `main.yml` files hold only a
comment: filling them is up to you. You do not have to use every folder. This
role will use `defaults/`, `tasks/`, `handlers/` and `meta/`.

## 📚 Exercise 3: fill in the role

Replace the content of `~/essai-roles/roles/motd/defaults/main.yml` with a
default value:

```yaml
---
motd_message: "Serveur géré par Ansible"
```

**Your turn**: write `~/essai-roles/roles/motd/tasks/main.yml`. It holds a
single task that uses `ansible.builtin.copy` to write `{{ motd_message }}` to
`/etc/motd`, with mode `"0644"`, and that notifies the
`Signaler le nouveau message` handler. Fill in:

```yaml
---
- name: Écrire le message d'accueil
  ansible.builtin.copy:
    content: "{{ ??? }}\n"
    dest: ???
    mode: "0644"
  notify: ???
```

A handler can be any task. This one prints a message. Write
`~/essai-roles/roles/motd/handlers/main.yml`:

```yaml
---
- name: Signaler le nouveau message
  ansible.builtin.debug:
    msg: "Nouveau message d'accueil : {{ motd_message }}"
```

The handler's name must match the `notify:` value exactly, character for
character.

## 📚 Exercise 4: call the role

Write the playbook `~/essai-roles/motd.yml`, next to the `roles/` folder:

```yaml
---
- name: Poser le message d'accueil
  hosts: web1.lab
  become: true
  roles:
    - role: motd
```

**Your turn**: predict how many tasks run, and whether the handler fires.
Then run:

```bash
ansible-playbook ~/essai-roles/motd.yml
```

```text
TASK [motd : Écrire le message d'accueil] **************************************
changed: [web1.lab]

RUNNING HANDLER [motd : Signaler le nouveau message] ***************************
ok: [web1.lab] => {
    "msg": "Nouveau message d'accueil : Serveur géré par Ansible"
}

PLAY RECAP *********************************************************************
web1.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**Your turn**: predict what these two commands give, then run them.

```bash
ansible-playbook ~/essai-roles/motd.yml
ansible-playbook ~/essai-roles/motd.yml -e motd_message=Maintenance
```

The first one gives `changed=0`, with no handler: the file is already right.
The second one overrides the value from `defaults/main.yml`, the file changes
and the handler fires. Check on web1:

```bash
ansible web1.lab -m ansible.builtin.command -a "cat /etc/motd"
```

```text
Maintenance
```

## 📚 Exercise 5: a role that cannot be found

Copy the playbook outside `~/essai-roles`, then run the copy:

```bash
cp ~/essai-roles/motd.yml ~/motd-ailleurs.yml
ansible-playbook ~/motd-ailleurs.yml
```

**Your turn**: read the error. Where did Ansible look for the role?

```text
[ERROR]: The role 'motd' was not found in: /home/<you>/roles:/home/<you>/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:/home/<you>
```

Ansible looks first in the `roles/` folder next to the playbook, then in the
`roles_path` paths. That is why the challenge puts its role in
`challenge/roles/`, next to `challenge/solution.yml`.

Delete the copy:

```bash
rm ~/motd-ailleurs.yml
```

## 📚 Exercise 6: the identity card

Open `~/essai-roles/roles/motd/meta/main.yml`. `init` filled it with sample
values: `your name`, `your role description`, and a `min_ansible_version` of
`2.2`.

**Your turn**: replace the content with a real card. Keep at least the
author, the description, the license, the minimum Ansible version in quotes
and the platform:

```yaml
---
galaxy_info:
  author: ???
  description: Pose le message d'accueil des serveurs
  license: MIT
  min_ansible_version: "2.16"
  platforms:
    - name: EL
      versions:
        - "9"
dependencies: []
```

Also open `~/essai-roles/roles/motd/README.md`: `init` put a template there.
Replace it with three lines that say what the role does, its `motd_message`
variable and its default value.

## 🧹 Clean up

Put web1 back as it was. At the start, `/etc/motd` is empty:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "truncate -s 0 /etc/motd"
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "service=http permanent=true immediate=true state=disabled"
rm -r ~/essai-roles
```

The course did not touch db1. The challenge is therefore intact:

```bash
dsoxlab check roles-creer-premier-role
```

The score is 0: this is the expected result.

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to write
an `nginx-server` role and deploy it on db1.lab.

## 💡 Going further

- **Why `defaults/` and not `vars/`**: a value from `defaults/` is easy to
  override, one from `vars/` almost never. That is the topic of the
  `roles/variables-defaults-vars` lab.
- **Prefix the variables** with the role name (`motd_message`,
  `webserver_state`) so they do not collide with another role's.
- **`firewalld` comes from the `ansible.posix` collection**, not from
  `ansible.builtin`: modules specific to a family of systems live in
  collections.
