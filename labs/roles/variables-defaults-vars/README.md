# Lab 59 — Variables `defaults/` vs `vars/` in a role

> 💡 **Prerequisite**: the 4 lab VMs respond to the Ansible ping.
>
> ```bash
> ansible all -m ansible.builtin.ping
> ```

## 🧠 Recap

🔗 [**Variables defaults vs vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/variables-defaults-vars/) (in French)

An Ansible role exposes **input variables** that the user can parameterize. Two directories for that:

- **`defaults/`**: default values, **overridable**. Level **2** out of 22 in the Ansible precedence (very low).
- **`vars/`**: internal constants. Level **15** out of 22: the play's `vars:` (level 12) does not replace them.

Two ways of calling the role still go above `vars/`:

- a `vars:` placed **under** `- role:`. Ansible applies it right after `vars/main.yml`, at the level 15 step: it beats `vars/`, but a task `vars:` or a `set_fact` still beat it;
- `--extra-vars` (`-e`) on the command line, level 22, which beats everything.

**Simple rule**: if the user MUST be able to change the value, it goes in `defaults/`. If it is an internal detail (system path, per-OS mapping), it goes in `vars/`.

This lab reuses the `webserver` role from **lab 58** to show this difference and the **precedence**. The course works on **web1.lab**, the challenge on **db1.lab**.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Tell **`defaults/main.yml`** (overridable) from **`vars/main.yml`** (internal).
2. Wire **variables into tasks** via `{{ var_name }}`.
3. Override variables from a **playbook**.
4. Predict who wins between `defaults/`, the play's `vars:`, `vars/`, the `vars:` under `- role:` and `-e`.
5. Use variables in a **Jinja2 template** (`nginx.conf.j2`).

## 🔧 Setup

```bash
cd $ANSIBLE_TRAINING/labs/roles/variables-defaults-vars
```

The playbooks you write in the exercises are named `essai-*.yml`. Git ignores them and `dsoxlab clean` deletes them.

## ⚙️ Layout

```text
labs/roles/variables-defaults-vars/
├── playbook.yml          ← demo: uses the default values, on web1.lab
├── roles/
│   └── webserver/
│       ├── tasks/main.yml
│       ├── defaults/main.yml    ← overridable
│       ├── vars/main.yml        ← internal
│       ├── handlers/main.yml
│       ├── meta/main.yml
│       └── templates/
│           └── nginx.conf.j2    ← template that CONSUMES the variables
└── challenge/
    ├── README.md
    ├── solution.yml      ← to write: your challenge solution
    ├── roles/            ← link to ../roles
    └── tests/
        └── test_functional.py
```

## 📚 Exercise 1 — Read `defaults/main.yml`

```bash
cat roles/webserver/defaults/main.yml
```

Count the variables. They all start with **`webserver_`**, the role name, so they do not collide with another role's.

🔍 **Observation**: you find 8. They are **public**: the role's user can redefine all of them in a playbook or in `group_vars/`.

## 📚 Exercise 2 — Read `vars/main.yml`

```bash
cat roles/webserver/vars/main.yml
```

4 variables start with a **double underscore** (`__webserver_config_dir`, etc.). It is a convention: "internal use, do not modify".

🔍 **Observation**: these are **system paths**, which do not depend on a choice of the user. In `defaults/`, any `group_vars/` could change them and break the role.

## 📚 Exercise 3 — Read the `nginx.conf.j2` template

```bash
cat roles/webserver/templates/nginx.conf.j2
```

Note each `{{ ... }}` and whether it comes from `defaults/` or `vars/`.

🔍 **Observation**: the template consumes **6 variables**:

- `webserver_worker_processes`, `webserver_worker_connections` and `webserver_listen_port`, from `defaults/`;
- `__webserver_log_dir`, `__webserver_pid_file` and `__webserver_html_dir`, from `vars/`.

For Jinja, they are just variables. Precedence happens earlier, when Ansible computes their value.

## 📚 Exercise 4 — Run with the DEFAULT values

```bash
ansible-playbook playbook.yml
```

The playbook overrides no variable. The role takes `webserver_listen_port: 80` and the default home page. Check from web1.lab:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab curl -s localhost
```

You read `<h1>Hello from web1.lab</h1>`. Run the playbook again: the `PLAY RECAP` shows `changed=0`.

## 📚 Exercise 5 — Override from the playbook

Copy the demo playbook:

```bash
cp playbook.yml essai-port.yml
```

In `essai-port.yml`, add under `- role: webserver` a `vars:` block that sets `webserver_listen_port` to **8008** and `webserver_index_content` to `"Custom message override"`. The block is indented at the same level as `role:`. Run `essai-port.yml`, then query the new port:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab curl -s localhost:8008
```

🔍 **Observation**: the answer is `Custom message override`. The values passed when calling the role won over `defaults/main.yml`.

Why 8008 and not a random port? web1.lab runs SELinux in `Enforcing` mode, and nginx cannot listen on any port. The web ports (80, 8008, 8009, 8080, 8443…) work. With 9090 or 12345, nginx refuses to start: `bind() to 0.0.0.0:9090 failed (13: Permission denied)`. The list of web ports is shown by `sudo semanage port -l | grep http_`.

## 📚 Exercise 6 — Two almost identical syntaxes, two opposite results

`vars/main.yml` "protects" the role's internal constants. Against what, exactly? Make your bet before running, then check.

Write two playbooks from `playbook.yml`. They override the same internal variable, `__webserver_html_dir`, the directory where the role puts the home page. The role creates that directory if it does not exist.

- **`essai-cas-a.yml`**: a `vars:` at **play** level, aligned with `hosts:`, that sets `__webserver_html_dir: /srv/cas-a`.
- **`essai-cas-b.yml`**: a `vars:` **under** `- role: webserver`, as in exercise 5, that sets `__webserver_html_dir: /srv/cas-b`.

Run both, one after the other, then look where the home page landed:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab ls /srv
```

🔍 **The result**:

| Case | What it is | Result |
| --- | --- | --- |
| **A**: play `vars:` | play variable, level 12 | **ignored**: the role's `vars/` (15) wins, `/srv/cas-a` does not exist |
| **B**: `vars:` under `- role:` | variables of the role call, applied right after `vars/main.yml` | **applied**: the page is in `/srv/cas-b` |

**The lesson**: `vars/main.yml` protects the role against a play `vars:`, and against nothing else. Two indentation steps in the YAML change the variable's category.

After case B, `curl -s localhost` answers **403**. nginx now serves `/srv/cas-b`, and that directory carries the SELinux label `var_t` instead of `httpd_sys_content_t` (compare with `ls -Zd /srv/cas-b /usr/share/nginx/html`). This is not the topic of the lab: run `ansible-playbook playbook.yml` again to go back to the default configuration.

## 📚 Exercise 7 — Override with `--extra-vars` (level 22, the highest)

```bash
ansible-playbook playbook.yml -e webserver_listen_port=8009
```

nginx now listens on 8009, and no file changed. Check with `curl -s localhost:8009` on web1.lab.

`-e` also goes above `vars/main.yml`. Run again with `-e __webserver_html_dir=/srv/cas-c`, then look for the home page with `ls /srv` as in exercise 6.

Finish with `ansible-playbook playbook.yml` to put web1.lab back in its default state.

## 🔍 Observations to note

- **Idempotence**: a second run of your solution must show `changed=0`
  everywhere in the `PLAY RECAP`. It is the mechanical signal of a playbook
  that follows best practices.
- **Explicit FQCN**: always prefer `ansible.builtin.<module>` (or the
  appropriate collection) over the short name. `ansible-lint --profile
  production` checks it.
- **Isolated reset**: `dsoxlab clean roles-variables-defaults-vars` uninstalls
  nginx on web1.lab and db1.lab, closes the opened ports and deletes your
  `essai-*.yml` playbooks.

## 🤔 Reflection questions

1. When should a variable go in `vars/` rather than `defaults/`?

2. Why prefix variables with the role name (`webserver_listen_port`)?

3. If the same variable is defined in `host_vars/web1.lab.yml` AND in the play's `vars:`, which one wins?

4. How can you **test the effect** of a variable change without rerunning the full deployment?

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to **override 3 variables** in a playbook that targets `db1.lab`:

- `webserver_listen_port: 8080`
- `webserver_worker_connections: 2048`
- `webserver_index_content: "Custom page from challenge lab 59 on {{ inventory_hostname }}"`

Automated tests via `pytest+testinfra` (6 tests):

```bash
dsoxlab check roles-variables-defaults-vars
```

## 💡 Going further

- **Read the official precedence**: 22 levels documented [here](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence). Level 20, "role params", means the keys placed directly on the role entry (`- role: webserver` followed by `webserver_listen_port: 8008` at the same level), not the `vars:` under `- role:`.
- **Several files in `defaults/`**: on complex roles, split into `defaults/main.yml`, `defaults/network.yml`, `defaults/security.yml`.
- **Per-distribution `vars/`**: `vars/RedHat.yml`, `vars/Debian.yml` loaded with `include_vars: "{{ ansible_os_family }}.yml"`. It is the usual pattern for multi-distribution roles.
- **Lab 60** will add **handlers** to the role: actions triggered by `notify:`.

## 🔍 Lint with `ansible-lint`

Before running the tests, check the quality of your `challenge/solution.yml`
with **`ansible-lint`**:

```bash
ansible-lint --profile production challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: add `ansible-lint --profile production` to a pre-commit
> hook to block any commit that would introduce anti-patterns.
