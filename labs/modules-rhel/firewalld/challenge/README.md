# Open the web stack without leaving the door open at reboot

## The situation

The application goes live on **web1.lab** tonight: the public site on HTTP and
HTTPS, plus two ports the dev team still needs for its staging instance. The
previous rollout is exactly why nobody trusts hand-typed firewall commands
anymore. The rules were applied at the console, worked all afternoon, and
vanished on the maintenance reboot: the site was unreachable at 6 a.m. and
nobody understood why. You rebuild the whole thing from **control-node.lab**.

Your mission:

1. Make sure firewalld is **installed, running and enabled at boot** on
   **web1.lab**, before writing any rule into thin air.
2. Allow the two **predefined web services** in the public zone, using their
   service names rather than raw port numbers.
3. Open the two **custom staging ports** in the same zone.
4. Every rule must be **active right now and survive the reboot**: getting only
   one of the two is precisely the trap that took the site down.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-firewalld/ (in French)

## The challenge

### Objective

On **web1.lab**, with a playbook written in
`labs/modules-rhel/firewalld/challenge/solution.yml`:

- firewalld is installed, running and enabled at boot;
- the predefined `http` and `https` services are allowed in the `public`
  zone;
- ports `8080/tcp` and `8443/tcp` are open in the same zone;
- every rule is active right away and still there after a reboot;
- a second run of the playbook changes nothing.

### Starting point

```yaml
---
- name: Challenge - firewalld web stack
  hosts: web1.lab
  become: true
  tasks:
    - name: Installer firewalld
      # to complete

    - name: Démarrer et activer firewalld
      # to complete

    - name: Autoriser les services web
      # to complete

    - name: Ouvrir les ports du staging
      # to complete
```

The modules and options are the ones from the course. Read exercises 3 and 4
again if you are unsure what survives a reboot.

### Run

```bash
ansible-playbook labs/modules-rhel/firewalld/challenge/solution.yml
ansible web1.lab -m ansible.builtin.command -a "firewall-cmd --list-all"
ansible web1.lab -m ansible.builtin.command -a "firewall-cmd --permanent --list-all"
```

Both lists must show the same services and the same ports.

### Automated validation

One test **reboots web1** (about 90 s). It is marked `slow`. It is there on
purpose: only a reboot proves that a rule survives, reading the permanent
configuration proves nothing about it. While you iterate, you can leave it
out:

```bash
pytest -m 'not slow' labs/modules-rhel/firewalld/challenge/tests/
```

Run the full suite at least once before considering the challenge done:

```bash
dsoxlab check modules-rhel-firewalld
```

### Reset

```bash
dsoxlab clean modules-rhel-firewalld
```

### Going further

- A zone is created with `ansible.posix.firewalld`, `zone:` and
  `state: present`, in permanent only, then a reload.
  `ansible.posix.firewalld_info` only reads the state of zones.
- `rich_rule:` filters by source address or limits the rate.
- `source:` puts a subnet in a zone (`source: 192.0.2.0/24`). A source bound to
  a zone without `ssh` can no longer open an SSH connection.
- Lint:

  ```bash
  ansible-lint labs/modules-rhel/firewalld/challenge/solution.yml
  ```
