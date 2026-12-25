# One role, two teams, two ports

## The situation

The `webserver` role works fine, but it hardcodes port 80. The database team now
wants the same role on **db1.lab** listening on **8080**, because 80 is already
taken by a monitoring agent. A colleague's first reflex was to edit the role's
tasks; you refuse. A role that must be edited to be reused is not a role, it is
a copy waiting to happen. The knobs belong to the caller, the internals do not.

Your mission, from **control-node.lab**:

1. Deploy the `webserver` role on **db1.lab** while **overriding** its listening
   port to **8080** and its worker connections to **2048**, from the playbook
   only, without touching the role.
2. Inject a custom index page that carries the target's own hostname.
3. Prove the override landed: the open firewalld port and the rendered
   configuration must reflect **8080**, not the shipped default.
4. Establish which variables are meant to be overridable and which are internal
   details the caller must never reach.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/variables-defaults-vars/ (in French)

## 🎯 Challenge — Override variables when calling the role

You have seen the `webserver` role parameterized by `defaults/main.yml`. The challenge is to **override** these values from a playbook that calls the role, and to **prove** that the new values are indeed applied.

### ✅ Objective

Write `solution.yml` that:

1. Targets **`db1.lab`** only.
2. Calls the `webserver` role with **3 overridden variables**:
   - `webserver_listen_port: 8080` (instead of 80)
   - `webserver_worker_connections: 2048` (instead of 1024)
   - `webserver_index_content: "Custom page from challenge lab 59 on {{ inventory_hostname }}"`

### 🧩 Instructions

Skeleton to complete (`challenge/solution.yml`):

```yaml
---
- name: Challenge — override a role's defaults when calling it
  hosts: ???
  become: ???
  roles:
    - role: webserver
      vars:                              # vars of the role call
        webserver_listen_port: ???       # 8080
        webserver_worker_connections: ???    # 2048
        webserver_index_content: "{{ ??? }}"   # with inventory_hostname
```

Run (note the env var `ANSIBLE_ROLES_PATH`, not `-e`):

```bash
ANSIBLE_ROLES_PATH=labs/roles/variables-defaults-vars/roles \
ansible-playbook labs/roles/variables-defaults-vars/challenge/solution.yml
```

> 💡 **Pitfalls**:
>
> - **Precedence**: a `vars:` placed under `- role:` is applied right after
>   the role's `vars/main.yml`. So it beats `defaults/` **and** `vars/`. A
>   `vars:` placed at play level (level 12) beats `defaults/` (level 2) but
>   not `vars/` (level 15). The challenge only asks you to change variables
>   from `defaults/`: both places work, and the skeleton's keeps the role
>   settings next to its call.
> - **`ANSIBLE_ROLES_PATH`** is an Ansible env var, **not a `-e`** of the
>   playbook. The `-e ansible_roles_path=...` configures nothing (it is an
>   extra-var useless to the play).
> - **Variables with `inventory_hostname`**: remember to put them in
>   quotes because `{{ }}` can be interpreted by YAML (`"{{ ... }}"`).

Check on `db1.lab`:

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab "sudo firewall-cmd --zone=public --list-ports"
# → 8080/tcp must appear

ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab "cat /usr/share/nginx/html/index.html"
# → Custom page from challenge lab 59 on db1.lab
```

### 🧪 Validation

The tests automatically check:

- nginx installed.
- nginx service started and enabled.
- Firewalld has port **8080/tcp** open (proof that `webserver_listen_port=8080` was passed when calling the role, **not** the value 80 from `defaults/`).
- The file `/usr/share/nginx/html/index.html` contains the **custom message** with the host name.
- `/etc/nginx/nginx.conf` contains `worker_connections 2048;`.
- A second run of `solution.yml` changes nothing.

```bash
dsoxlab check roles-variables-defaults-vars
```

### 🚀 Going further

- Move the `vars:` block to play level, aligned with `hosts:`. Run again: the result is the **same**, because the three variables come from `defaults/`.
- Add to the same block, still at play level, `__webserver_html_dir: /srv/cas-a`. The page stays in `/usr/share/nginx/html`: `vars/` (level 15) wins over the play `vars:` (level 12). Then put the block back under `- role:`: this time the override applies.
- Run again with `-e webserver_listen_port=8009`: this value **wins over everything** (level 22, the top of the precedence). A port such as 9090, on the other hand, makes nginx fail to start: SELinux refuses to let it listen (`bind() to 0.0.0.0:9090 failed (13: Permission denied)`).

---

Good luck! 🧠

### 🧹 Reset

To replay the challenge in a neutral state:

```bash
dsoxlab clean roles-variables-defaults-vars
```

This command uninstalls nginx on web1.lab and db1.lab, removes its
configuration and the test directories, and closes the ports opened in
firewalld. You can then run the solution again from scratch.
