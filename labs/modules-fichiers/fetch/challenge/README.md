# Collect the OS inventory before the migration window

## The situation

Management wants to know exactly which distribution release runs on each server
before signing off the migration plan, and "I checked, they're all the same"
does not count as evidence. You need the raw `/etc/os-release` of every managed
node, filed on **control-node.lab** under a predictable name, ready to diff and
to attach to the plan. Screenshots of SSH sessions are not an inventory: the
collection has to be replayable when the fleet grows.

Your mission:

1. Pull **`/etc/os-release`** from **web1.lab** and **db1.lab** back to the
   control node, each landing in a **flat file named after its short hostname**
   (no per-host subtree, no `.lab` suffix).
2. Tag **web1.lab** with a lab identity file, then bring that file back to the
   control node as well: the same play both pushes and retrieves.
3. Make the destination paths **derive from the inventory**, not from a
   hand-written list of hostnames.
4. Make the playbook **idempotent**: a test runs it again, and this second run
   must show `changed=0` everywhere.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-fetch/ (in French)

## 🎯 Challenge — Collect `os-release` with `fetch:`

### ✅ Objective

`fetch:` is the **inverse** of `copy:`: it pulls a file back from the **managed
node** to the **control node**. This challenge demonstrates it on **2 hosts**.

### 🧩 Tasks

#### Play 1 — Collection on web1 AND db1

Target: `hosts: web1.lab,db1.lab` (2 hosts as an explicit pattern).

For each host, **pull back `/etc/os-release`** into a local file named after
the short hostname (without `.lab`):

| Host | File collected on the control node |
| --- | --- |
| `web1.lab` | `collected/web1-os-release.txt` |
| `db1.lab` | `collected/db1-os-release.txt` |

`collected/` is the folder at the **root of the repository**, not a folder next
to your playbook: a relative `dest:` starts from the playbook's folder, and the
tests would not find it. Anchor the destination on the inventory, as in
exercise 3 of the course.

#### Play 2 — web1-specific tag

Target: `hosts: web1.lab` only.

1. Write (`copy: content:`) the file `/etc/lab-tag.txt` on web1 with the
   content `RHCE-LAB-2026`.
2. Pull it back (`fetch:`) to the control node into `collected/web1-tag.txt`,
   the same `collected/` folder at the root of the repository.

### 🧩 Stuck?

```bash
dsoxlab hint modules-fichiers-fetch
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧩 Skeleton

```yaml
---
- name: Play 1 - collecte os-release sur 2 hôtes
  hosts: web1.lab,db1.lab
  become: true

  tasks:
    - name: Rapatrier /etc/os-release dans collected/ à la racine du dépôt
      ansible.builtin.fetch:
        src: ???
        dest: ???
        flat: ???

- name: Play 2 - tag spécifique web1
  hosts: web1.lab
  become: true

  tasks:
    - name: Écrire /etc/lab-tag.txt
      ansible.builtin.copy:
        content: ???
        dest: ???
        mode: "0644"

    - name: Rapatrier le tag
      ansible.builtin.fetch:
        src: ???
        dest: ???
        flat: ???
```

> 💡 **Pitfalls**:
>
> - **`fetch:`** copies **from the managed node to the control node** (inverse
>   of `copy:`). For backups, audits, debugging.
> - **`flat: true`**: no subdirectory per host (the file is placed directly
>   in `dest`). Without it, `dest/<hostname>/<src>` is created.
> - **`fail_on_missing`** defaults to `true`: a missing source file makes
>   the task fail.
> - **Relative `dest:`**: it starts from the playbook's folder, not from the
>   root of the repository.
> - **`dest/<hostname>/`**: lets you differentiate the fetches of several
>   hosts. Do not combine with `flat: true`.

### 🚀 Run

```bash
ansible-playbook labs/modules-fichiers/fetch/challenge/solution.yml
ls -la collected/
cat collected/web1-tag.txt
```

### 🧪 Automated validation

```bash
pytest -v labs/modules-fichiers/fetch/challenge/tests/
```

The test inspects files **on the control node** (not testinfra/SSH).

### 🧹 Reset

```bash
dsoxlab clean modules-fichiers-fetch
```

### 💡 Going further

- **`fetch: flat: false`** (default): Ansible creates
  `dest/<hostname>/<full_path>`. Useful to preserve the original tree during
  a multi-host audit.
- **Typical use case**: log collection, config dumps, pre-deployment snapshots.
  Combine with `synchronize:` for entire directories.
- **Lint**:

   ```bash
   ansible-lint labs/modules-fichiers/fetch/challenge/solution.yml
   ```
