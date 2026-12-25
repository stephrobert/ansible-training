# Settle the argument about which port the app really uses

## The situation

The team has been going in circles for two days. The application listens on the
standard port everywhere, except on the web tier, which uses another, except on
**web1.lab**, which was moved again for a conflict nobody documented. Three
different answers depending on who you ask, and the variable is spread across
three inventory levels that override each other. Reading the YAML is not enough:
what settles it is what Ansible **resolves at runtime**, on each host, from
**control-node.lab**.

Your mission:

1. Spread the application port, `app_port`, across the inventory's **three
   levels**: the default for everyone, the web tier's override, and
   **web1.lab**'s specific value. Each value goes in its own file, in
   `group_vars/` or `host_vars/` next to `inventory/hosts.yml`, which you do
   not modify.
2. Write a play targeting **all hosts** that drops on each one a marker holding
   **the port resolved for that host**, named after the host itself.
3. Prove the precedence on the three managed nodes: **web1.lab** takes its
   host-level value, **web2.lab** takes the group's, and **db1.lab** falls back
   to the default.
4. Run it against the **lab inventory**, without which none of the group
   variables load and the demonstration proves nothing.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/group-vars-host-vars/ (in French)

## 🎯 Challenge — Demonstrate precedence with a playbook

Once your three files are written, `ansible-inventory --host` must give the right `app_port` value for each host. The playbook proves it on the machines: it drops on each one a marker file holding the value of `app_port` resolved for that host.

### ✅ Objective

Write `solution.yml` that:

1. Targets **all the hosts** (`hosts: all`)
2. Lays down a marker file `/tmp/lab55-port-{{ inventory_hostname }}.txt` that contains the value of `app_port` resolved for the current host
3. Uses the `ansible.builtin.copy:` module (with `content:`)

The inventory to use: **the one of the parent lab** (`../inventory/hosts.yml`), not the one of the challenge.

### 🧩 Instructions

Skeleton to complete:

```yaml
---
- name: Challenge — démontrer la précédence des variables
  hosts: ???                            # all the hosts of the inventory
  become: ???
  gather_facts: false
  tasks:
    - name: Poser un marqueur par hôte avec la valeur de app_port résolue
      ansible.builtin.copy:
        dest: ???                       # /tmp/lab55-port-<inventory_hostname>.txt
        content: "port resolu pour {{ ??? }} : {{ ??? }}\n"
        mode: "0644"
```

> 💡 **Traps**:
>
> - **Variable precedence** (from weakest to strongest):
>   `group_vars/all` < `group_vars/<group>` < `host_vars/<host>`. So on
>   web1, the `host_vars/web1.lab.yml` wins over `group_vars/webservers.yml`.
> - **Challenge inventory**: use `-i inventory/hosts.yml` of the lab (not the
>   root inventory of the repo). Otherwise the `group_vars` are not loaded.
> - **`inventory_hostname`**: it is the name **in the inventory** (`web1.lab`),
>   not the system hostname. To be preferred in playbooks.
> - **`become: false`** is enough: `/tmp` is writable by everyone, and the
>   `ansible` user can write its own files.

Run the solution from the **lab folder**:

```bash
cd labs/inventaires/group-vars-host-vars/
ansible-playbook -i inventory/hosts.yml challenge/solution.yml
```

Check the files on each host:

   ```bash
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab cat /tmp/lab55-port-web1.lab.txt
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web2.lab cat /tmp/lab55-port-web2.lab.txt
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab  cat /tmp/lab55-port-db1.lab.txt
   ```

   Expected outputs:

   ```text
   port resolu pour web1.lab : 9090
   port resolu pour web2.lab : 8080
   port resolu pour db1.lab : 80
   ```

### 🧪 Validation

The `tests/test_functional.py` file automatically checks:

- `group_vars/all`, `group_vars/webservers` and `host_vars/web1.lab` exist next to `inventory/hosts.yml`, as a `.yml` file or a directory.
- `ansible-inventory --host` resolves `app_port` to `9090` for `web1.lab`, `8080` for `web2.lab` and `80` for `db1.lab`.
- On each host, `/tmp/lab55-port-<host>.txt` holds exactly the expected line above, with mode `0644`.
- A second run of the playbook changes nothing.

```bash
pytest -v challenge/tests/
```

### 🚀 Going further

- Add `app_port: 5555` in `--extra-vars` on the command line and observe: the value **overrides** everything (priority 22 out of 22).
- Add a `group_vars/webservers/main.yml` folder instead of a `webservers.yml` file: Ansible accepts both formats, but not both at once for the same group (the file is then ignored, with no message). Prefer the **folder** if you split into several files (`main.yml`, `vault.yml`, `network.yml`).
- Create a new host `db2.lab` in `dbservers` without any specific variable: it inherits `app_port: 80`.

---

Good luck! 🧠

### 🧹 Reset

To replay the challenge in a neutral state:

```bash
dsoxlab clean inventaires-group-vars-host-vars
```

This target uninstalls/removes what the solution set down on the managed nodes
(packages, files, services, firewall rules) so that you can rerun the solution
from scratch.
