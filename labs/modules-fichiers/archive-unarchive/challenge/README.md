# Prove the backup and restore chain actually works

## The situation

**db1.lab** carries a data directory that has never been backed up, and the
disaster recovery plan says the restore procedure is "documented". Nobody has
ever run it. Your manager wants the full chain demonstrated end to end before
the audit: produce an archive, restore it elsewhere, and show both sides match.
The whole thing has to run from **control-node.lab** as a playbook a cron job
could replay every night without churning the disk.

Your mission:

1. Set up the source data on **db1.lab** under `/opt/data-source/`, then
   produce the compressed archive **`/opt/backup/data.tar.gz`** from it.
2. Restore that archive into **`/opt/restored/`**, with the files directly in
   that directory, no subdirectory. The archive lives **on the managed node**,
   not on your control node.
3. Make the playbook **idempotent**: a test runs it again, and this second run
   must show `changed=0` everywhere.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/archive-unarchive/ (in French)

## Challenge: `archive` + `unarchive` (back up and restore)

### Objective

On **db1.lab**, demonstrate the full chain:

1. **Prepare**: create `/opt/data-source/` with 3 files `file1.txt`,
   `file2.txt`, `file3.txt` (content `Donnee 1`, `Donnee 2`, `Donnee 3`).
2. **Archive**: produce `/opt/backup/data.tar.gz` (format `gz`) from the source
   directory.
3. **Extract**: restore the archive into `/opt/restored/`, so that
   `/opt/restored/file1.txt` exists.

### Key modules

- `community.general.archive`: creates an archive (`.tar.gz`, `.zip`, etc.).
- `ansible.builtin.unarchive`: extracts an archive, shipped with `ansible-core`.

> The `archive` module lives in **`community.general`**, not in
> `ansible.builtin`. `ansible.builtin.archive` raises no error: ansible-core
> routing redirects it silently. Your playbook runs, and
> `ansible-lint --profile production` still rejects it (rule
> `fqcn[canonical]`).

### Skeleton

```yaml
---
- name: Challenge - archive + unarchive
  hosts: db1.lab
  become: true

  tasks:
    # Préparation
    - name: Répertoire source
      ansible.builtin.file:
        path: /opt/data-source
        state: directory
        mode: "0755"

    - name: Trois fichiers de données
      ansible.builtin.copy:
        content: "Donnee {{ item }}\n"
        dest: "/opt/data-source/file{{ item }}.txt"
        mode: "0644"
      loop: ???

    # Archivage
    - name: Répertoire de backup
      ansible.builtin.file:
        path: /opt/backup
        state: directory
        mode: "0755"

    - name: Archiver le dossier source
      community.general.archive:
        path: ???
        dest: ???
        format: ???
        mode: "0644"

    # Extraction
    - name: Répertoire pour extraction
      ansible.builtin.file:
        path: /opt/restored
        state: directory
        mode: "0755"

    - name: Extraire l'archive
      ansible.builtin.unarchive:
        src: ???
        dest: ???
        remote_src: ???
```

**Pitfalls**:

> - **`remote_src:`**: without `true`, `unarchive` looks for the archive on the
>   control node, and the task fails.
> - **The trailing slash of `path:`** decides whether the archive keeps the
>   `data-source/` directory. List it with `tar tzf` before restoring it.
> - **`creates:`** is not needed for the restore to converge: `unarchive`
>   already compares the archive with the extracted files. With `creates:`, the
>   task is skipped as long as the file exists, even when the archive changes.
> - **`archive`** lives in **`community.general`**, not `ansible.builtin`.

### Run

```bash
ansible-playbook labs/modules-fichiers/archive-unarchive/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "ls -la /opt/data-source /opt/backup /opt/restored"
```

Run the playbook again: the recap must show `changed=0`.

### Automated validation

```bash
pytest -v labs/modules-fichiers/archive-unarchive/challenge/tests/
```

### Reset

```bash
dsoxlab clean modules-fichiers-archive-unarchive
```

### Going further

- **`format: zip`, `bz2`, `xz`**: other formats.
- **`exclusion_patterns:`** on `archive`: exclude files found in the directory
  (for example `*.log`).
- **Timestamped backup**:

  ```yaml
  dest: "/opt/backup/data-{{ ansible_facts['date_time']['iso8601_basic_short'] }}.tar.gz"
  ```

  A dated archive on every run: no longer idempotent, but that is what you want
  to keep a history.
- **Lint**:

  ```bash
  ansible-lint labs/modules-fichiers/archive-unarchive/challenge/solution.yml
  ```
