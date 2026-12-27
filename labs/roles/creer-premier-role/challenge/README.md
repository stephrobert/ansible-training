# Stop copy-pasting the same web server playbook

## The situation

Your team ships web servers by copy-pasting the same twenty tasks into every new
playbook. Last week a firewall rule was fixed in one copy and forgotten in the
four others, and a host went live with HTTP closed. The lead has had enough:
anything reusable now ships as a **role**. A `webserver` role (nginx) already
exists as a model and was handed to you ready-made, and a new internal app
needs a web server on **db1.lab**. This time you write the role yourself.

Your mission, from your workstation:

1. Scaffold an **`nginx-server` role** with the standard layout: `tasks/`,
   `defaults/`, `handlers/`, `meta/` and a `README.md`.
2. Have it install **nginx**, start and enable it, and open HTTP in firewalld
   **persistently**, without sacrificing idempotence.
3. Expose an overridable default in `defaults/main.yml` and wire a
   **`Restart nginx`** handler triggered by `notify:`.
4. Call the role from a playbook targeting **db1.lab** only.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/creer-premier-role/ (in French)

## 🎯 Challenge — Write your own role and deploy it on db1.lab

You deployed the `webserver` role on `web1.lab`, but that role was **provided ready-made**. The challenge is to **create a role yourself** named `nginx-server` on the same structural model, and to deploy it on `db1.lab`.

The goal: practice **creating a role from scratch**, from `ansible-galaxy role init` all the way to calling it from a playbook. The deployed software does not change: the role structure is the subject.

### ✅ Objective

Write `solution.yml` that:

1. Targets **`db1.lab`** only.
2. Calls an `nginx-server` role **that you will create** with:
   - `roles/nginx-server/tasks/main.yml` that installs **nginx**, starts it, opens HTTP in firewalld
   - `roles/nginx-server/defaults/main.yml` with at least `nginx_state: present`
   - `roles/nginx-server/handlers/main.yml` with `Restart nginx`
   - `roles/nginx-server/meta/main.yml` minimal (galaxy_info)
   - `roles/nginx-server/README.md` minimal

### 🧩 Instructions

#### 1. Create the role structure

From the root of the repository:

```bash
ansible-galaxy role init --init-path labs/roles/creer-premier-role/challenge/roles nginx-server
ls labs/roles/creer-premier-role/challenge/roles/nginx-server
```

`init` creates eight folders (`defaults`, `files`, `handlers`, `meta`, `tasks`,
`templates`, `tests`, `vars`) and a `README.md`.

#### 2. Complete `tasks/main.yml`

```yaml
---
- name: Installer nginx
  ansible.builtin.dnf:
    name: ???
    state: ???
  notify: ???                     # the handler to trigger

- name: Démarrer + activer nginx
  ansible.builtin.systemd_service:
    name: ???
    state: ???
    enabled: ???

- name: Ouvrir HTTP dans firewalld (persistant + immédiat)
  ansible.posix.firewalld:
    service: ???                  # standard service (not a hard-coded port)
    permanent: ???
    immediate: ???
    state: ???
```

#### 3. Complete `defaults/main.yml`

```yaml
---
nginx_state: ???                   # package 'present' by default
```

#### 4. Complete `handlers/main.yml`

```yaml
---
- name: Restart nginx
  ansible.builtin.systemd_service:
    name: nginx
    state: ???                     # restarted
```

#### 5. Write `solution.yml` (skeleton to complete)

```yaml
---
- name: "Challenge : déployer nginx via un rôle"
  hosts: ???
  become: ???
  roles:
    - role: ???                    # name of the directory under challenge/roles/
```

#### 6. Run from the repo root

```bash
ansible-playbook labs/roles/creer-premier-role/challenge/solution.yml
```

Ansible finds the role in `challenge/roles/`, the `roles/` folder next to
`solution.yml`.

> 💡 **Pitfalls**:
>
> - **Idempotence** of the role: `state: started` (and not `restarted`) in
>   `tasks/`. The `restarted` only goes in `handlers/` (triggered
>   conditionally by a `notify`).
> - **`firewalld`**: `service: http` rather than `port: 80/tcp`. It is
>   more readable and more portable (the service is defined in
>   `/usr/lib/firewalld/services/`).
> - **`ansible-galaxy role init`** creates 8 folders: you do not need to
>   fill all of them. `defaults/`, `tasks/`, `handlers/`, `meta/`
>   are enough here.

#### 7. Test

   ```bash
   curl http://db1.lab/
   ```

   Expected output: the test page AlmaLinux ships with nginx, titled
   `Test Page for the HTTP Server on AlmaLinux`.

### 🧪 Validation

```bash
dsoxlab check roles-creer-premier-role
```

The tests check:

- The `nginx` package is installed on `db1.lab`.
- The `nginx` service is `running` and `enabled`.
- nginx listens on port 80.
- The `http` service is open in firewalld.
- A local HTTP request on db1.lab returns **200**.
- Your playbook calls an `nginx-server` role that holds `tasks/main.yml`,
  `defaults/main.yml`, `handlers/main.yml` and `meta/main.yml`.
- `nginx_state` really decides the package state: with
  `-e nginx_state=absent`, the install task changes.
- When the package changes, the `Restart nginx` handler runs.
- A second run of your playbook changes nothing.

### 🚀 Going further

- Refactor the role so that it accepts an `nginx_listen_port` parameter and templates `nginx.conf` accordingly. Caution: a non-standard port requires an SELinux label. This is the subject of the `roles/variables-defaults-vars` lab.
- Compare the `ansible-playbook` outputs with `--check --diff` before the real run.
- Extend the role to also install `php-fpm` as a dependency: that is the subject of the `roles/dependencies` lab.

---

Good luck! 🧠

### 🧹 Reset

To replay the challenge in a neutral state:

```bash
dsoxlab clean roles-creer-premier-role
```

This target uninstalls/removes what the solution set up on the managed
nodes (packages, files, services, firewall rules) so that you can
re-run the solution from scratch.
