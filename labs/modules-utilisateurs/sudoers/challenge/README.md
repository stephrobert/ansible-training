# Rebuild sudo rights after the "everyone is root" era

## The situation

The audit of **db1.lab** found what happens when sudo grows organically: a
handful of people effectively hold full root, passwordless, and nobody
remembers granting it. Three legitimate needs remain, and only three. Alice
administers the box, but must retype her password so a stolen open terminal is
not a free root shell. The ops team automates and cannot stop on a prompt. And
Alice must be able to run the deployment script **as the service account**,
without becoming root for it. One typo in a sudo file goes unnoticed at
deployment time: the rule does not apply, and sudo prints the error on every
call. So nothing gets written unvalidated.

Your mission:

1. From **control-node.lab**, set up the prerequisites on **db1.lab**: the
   accounts, the ops group, and its membership.
2. Grant Alice **full sudo with a password required**, and the ops group **full
   sudo without a password**: mind the module's default here, it does not lean
   the way you would hope.
3. Let Alice run **only the deployment script**, and **as the deploy account**,
   not as root.
4. Land each rule in its **own file under `/etc/sudoers.d/`**, syntax-validated
   before it ever reaches the disk.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/utilisateurs/module-sudoers/ (in French)

## 🎯 Challenge — Granular sudo rules

### ✅ Objective

On **db1.lab**, create **3 sudo rules** in `/etc/sudoers.d/` via the
`community.general.sudoers` module.

### 🧩 Rules to provision

| File | User/Group | Commands | Password? | RunAs |
| --- | --- | --- | --- | --- |
| `lab-rhce-alice` | user `alice` | `ALL` | **yes** (with password) | (default) |
| `lab-rhce-ops-team` | group `ops-team` | `ALL` | no (`NOPASSWD`) | (default) |
| `lab-rhce-alice-as-deploy` | user `alice` | `/opt/myapp/bin/deploy.sh` | no | `deploy` |

### 🧩 Prerequisites (`users` step)

Before the sudo rules, create:

- Users: `alice`, `bob`, `deploy`.
- Group: `ops-team`.
- `bob` member of the `ops-team` group (`groups: ops-team, append: true`).

### 🧩 Stuck?

```bash
dsoxlab hint modules-utilisateurs-sudoers
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧩 Skeleton

```yaml
---
- name: Challenge - règles sudo granulaires
  hosts: db1.lab
  become: true

  tasks:
    - name: Pré-requis users
      ansible.builtin.user:
        name: "{{ item }}"
        state: present
        shell: /bin/bash
      loop: ???

    - name: Pré-requis groupe ops-team
      ansible.builtin.group:
        name: ???
        state: present

    - name: bob membre de ops-team
      ansible.builtin.user:
        name: ???
        groups: ???
        append: ???

    - name: Sudo complet pour alice (avec password)
      community.general.sudoers:
        name: ???
        user: ???
        commands: ???
        nopassword: ???
        state: present

    - name: Sudo complet pour ops-team (NOPASSWD)
      community.general.sudoers:
        name: ???
        group: ???
        commands: ???
        nopassword: ???
        state: present

    - name: alice peut lancer deploy.sh en tant que deploy
      community.general.sudoers:
        name: ???
        user: ???
        runas: ???
        commands: ???
        nopassword: ???
        state: present
```

> 💡 **Traps**:
>
> - **`nopassword:`** is `true` by default on `community.general.sudoers`.
>   To require a password: **`nopassword: false`** explicitly.
>   Classic forgetful mistake.
> - **`commands:`** accepts a **list**. Format: absolute path of the
>   command (`/usr/bin/systemctl`), not just the name.
> - **`runas:`** = destination user of `sudo`. By default
>   `root`. For `sudo -u app`: `runas: app`.
> - **Generated file**: `/etc/sudoers.d/<name>` (not `/etc/sudoers`).
>   The module has `visudo -cf` check it before writing it: that is its
>   `validation:` option, enabled by default.

### 🚀 Run

```bash
ansible-playbook labs/modules-utilisateurs/sudoers/challenge/solution.yml
ansible db1.lab -b -m ansible.builtin.shell -a "ls -la /etc/sudoers.d/lab-rhce-*"
ansible db1.lab -b -m ansible.builtin.shell -a "visudo -cf /etc/sudoers"
```

### 🧪 Automated validation

```bash
pytest -v labs/modules-utilisateurs/sudoers/challenge/tests/
```

The test also checks that each file belongs to root, with mode **0440**, as
the module sets it. With another mode, `visudo -c` reports `bad permissions`.
A file that everyone can write, or that does not belong to root, is rejected
by `sudo`.

### 🧹 Reset

```bash
dsoxlab clean modules-utilisateurs-sudoers
```

### 💡 Going further

- **`validation: required`**: with the default `detect`, the module skips the
  check when `visudo` is missing from the machine. With `required`, the task
  fails in that case instead of writing an unchecked rule.
- **`Defaults`**: the module does not write `Defaults` lines (its `setenv:`
  option only adds the `SETENV` tag to the rule). For a
  `Defaults env_keep+="HTTP_PROXY"`, put a file in `/etc/sudoers.d/` with
  `template:` and `validate: /usr/sbin/visudo -cf %s`.
- **Lint**:

   ```bash
   ansible-lint labs/modules-utilisateurs/sudoers/challenge/solution.yml
   ```
