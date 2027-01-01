# Lab: the `archive` and `unarchive` modules (compress and extract)

> **Standalone lab.** Only prerequisite: the lab VMs answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a VM does not answer, run `mise install && dsoxlab provision` at the root
> of the repository (see the [root README](../../../README.md#installation)).

## Reminder

[**Ansible archive and unarchive modules**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/archive-unarchive/) (in French)

`community.general.archive` creates an archive (`tar.gz`, `tar.bz2`, `tar.xz`,
`zip`) on the managed node, from one or more paths of that same managed node.
`ansible.builtin.unarchive` does the opposite: it extracts an archive into a
directory of the managed node. That archive can come from the control node, from
a URL or from the managed node itself.

The `archive` module lives in the `community.general` collection, not in
`ansible-core`. Always write `community.general.archive`:
`ansible.builtin.archive` runs too, through an ansible-core redirect, but
`ansible-lint --profile production` rejects it (rule `fqcn[canonical]`).

## Objectives

By the end of this lab, you will be able to:

1. Create an archive on the managed node and restore it, with two tasks that
   converge.
2. Predict what the trailing slash of `path:` changes in the archive.
3. Remove the parent directory at extraction with `--strip-components`.
4. Say what `creates:` brings to `unarchive`, and what it costs.
5. Deploy an archive that sits on the control node.
6. Diagnose three common `unarchive` errors.
7. Exclude a file from an archive.

## Setup

`dsoxlab run modules-fichiers-archive-unarchive` puts db1 back in its starting
state. Work from the root of the repository (`cd $ANSIBLE_TRAINING`) and write
your playbooks in `labs/modules-fichiers/archive-unarchive/lab.yml`. Each
exercise replaces the content of that file, and runs with:

```bash
ansible-playbook labs/modules-fichiers/archive-unarchive/lab.yml
```

The course works in `/srv/atelier/` on db1. The challenge uses other
directories.

## Exercise 1: archive, then restore

Here is a complete playbook. It writes three notes, archives them, then restores
the archive into another directory:

```yaml
---
- name: Sauvegarder et restaurer des notes
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer les dossiers de l'atelier
      ansible.builtin.file:
        path: "{{ item }}"
        state: directory
        mode: "0755"
      loop:
        - /srv/atelier/notes
        - /srv/atelier/archives
        - /srv/atelier/restaure

    - name: Écrire trois notes
      ansible.builtin.copy:
        content: "Note {{ item }}\n"
        dest: "/srv/atelier/notes/{{ item }}.txt"
        mode: "0644"
      loop: [a, b, c]

    - name: Archiver le dossier des notes
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/notes.tar.gz
        format: gz
        mode: "0644"

    - name: Restaurer l'archive
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/restaure
        remote_src: true
```

`remote_src: true` tells `unarchive` that the archive is already on the managed
node. `mode:` sets the permissions of the archive: without it,
`ansible-lint --profile production` flags the task (rule
`risky-file-permissions`). The destination directory is created before the
extraction: exercise 6 shows why.

Run the playbook, then look at what the archive holds:

```bash
ansible db1.lab -m ansible.builtin.command -a "tar tzf /srv/atelier/archives/notes.tar.gz"
```

Before running it a second time, write down what the « Archiver » and
« Restaurer » tasks will answer.

<details><summary>Answer</summary>

The archive holds the three files, with no directory around them:

```text
a.txt
b.txt
c.txt
```

On the second run, both tasks answer `ok` and the recap shows `changed=0`.
`archive` still recreates the file on every run: its modification time changes.
To answer, it compares the file names and a checksum of their tar headers
(size, date, permissions), not their content. An `ok` from `archive` therefore
does not prove that nothing changed. `unarchive` compares the content of the archive with the files already
extracted, and extracts nothing when they are identical. No option is needed for
this restore to converge.

</details>

## Exercise 2: the trailing slash of `path:`

Write a one-task playbook that archives the same directory, this time
**without** a trailing slash, into `/srv/atelier/archives/notes-parent.tar.gz`.

Before listing the archive with `tar tzf`, write down what you expect to find in
it.

<details><summary>Answer</summary>

```yaml
    - name: Archiver le dossier, sans slash final
      community.general.archive:
        path: /srv/atelier/notes
        dest: /srv/atelier/archives/notes-parent.tar.gz
        format: gz
        mode: "0644"
```

```text
notes/a.txt
notes/b.txt
notes/c.txt
```

Without a trailing slash, the archive keeps the `notes/` directory. With the
trailing slash, it only keeps its content. A wildcard (`/srv/atelier/notes/*`)
gives the same result as the trailing slash. The choice decides where the files
land at extraction: always list the archive before deploying it.

</details>

## Exercise 3: extract without the parent directory

Archives published by open source projects almost always have a parent
directory, like `notes-parent.tar.gz`. Complete this task so that `a.txt` lands
directly in `/srv/atelier/plat`, with no `notes/` directory:

```yaml
---
- name: Extraire sans le dossier parent
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer le dossier plat
      ansible.builtin.file:
        path: /srv/atelier/plat
        state: directory
        mode: "0755"

    - name: Extraire en retirant le premier niveau
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes-parent.tar.gz
        dest: /srv/atelier/plat
        remote_src: true
        extra_opts:
          - ???
```

Check with `find /srv/atelier/plat -type f`.

<details><summary>Answer</summary>

```yaml
        extra_opts:
          - --strip-components=1
```

`extra_opts` passes options to `tar`. `--strip-components=1` removes the first
level of every path: `notes/a.txt` becomes `a.txt`.

</details>

## Exercise 4: what `creates:` really does

Take the playbook of exercise 1 and make two changes:

- add `creates: /srv/atelier/restaure/a.txt` to the « Restaurer l'archive »
  task;
- change the content of the notes to `"Note {{ item }}, version 2\n"`.

Run the playbook. Before reading the restored file, write down what it holds:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /srv/atelier/notes/a.txt /srv/atelier/restaure/a.txt"
```

<details><summary>Answer</summary>

The « Restaurer » task answers `skipping`, and the restored file kept the old
version:

```text
Note a, version 2
Note a
```

`creates:` only checks one thing: does the file exist? Here it exists since
exercise 1, so the task is skipped, even though the archive changed. `creates:`
is not needed for `unarchive` to converge, as exercise 1 showed. It avoids
reading a large archive on every run, when you accept never redeploying it.

Remove the `creates:` line and run again: the restore answers `changed`, and the
restored file holds `Note a, version 2`.

</details>

## Exercise 5: an archive that comes from the control node

Without `remote_src:`, `unarchive` looks for the archive on the control node,
copies it to the managed node, then extracts it. To get an archive on the
control node, the first play brings it back with `fetch`, covered in the
previous lab.

Complete the last task to extract `files/notes.tar.gz` into
`/srv/atelier/copie`:

```yaml
---
- name: Rapatrier l'archive sur le control node
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Rapatrier notes.tar.gz
      ansible.builtin.fetch:
        src: /srv/atelier/archives/notes.tar.gz
        dest: "{{ playbook_dir }}/files/notes.tar.gz"
        flat: true

- name: Déployer l'archive depuis le control node
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer le dossier de copie
      ansible.builtin.file:
        path: /srv/atelier/copie
        state: directory
        mode: "0755"

    - name: Extraire l'archive du control node
      ansible.builtin.unarchive:
        src: ???
        dest: ???
```

Run it twice, then check with `find /srv/atelier/copie -type f`.

<details><summary>Answer</summary>

```yaml
        src: files/notes.tar.gz
        dest: /srv/atelier/copie
```

A relative `src:` is looked up in the `files/` directory next to the playbook.
The archive was brought back to
`labs/modules-fichiers/archive-unarchive/files/notes.tar.gz`. On the second run,
the three tasks answer `ok`.

This is how you deploy an archive stored in the Ansible repository, with a
controlled version and no Internet access from the servers.

</details>

## Exercise 6: diagnose three errors

Each task below fails. Read the message, then find the cause and the fix before
opening the answer. You can run each task to see the message yourself.

**Task 1**

```yaml
    - name: Restaurer dans un dossier neuf
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/neuf
        remote_src: true
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "dest '/srv/atelier/neuf' must be an existing dir"}
```

**Task 2**

```yaml
    - name: Restaurer l'archive de db1
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/restaure
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "Task failed: Could not find or access '/srv/atelier/archives/notes.tar.gz' on the Ansible Controller."}
```

**Task 3**

```yaml
    - name: Télécharger et extraire node_exporter
      ansible.builtin.unarchive:
        src: https://github.com/prometheus/node_exporter/releases/download/v1.10.2/node_exporter-1.10.2.linux-amd64.tar.gz
        dest: /srv/atelier/restaure
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "Unsupported option, an URI src (https://github.com/prometheus/node_exporter/releases/download/v1.10.2/node_exporter-1.10.2.linux-amd64.tar.gz) is only supported when remote_src is True"}
```

<details><summary>Answer</summary>

1. `unarchive` does not create its destination directory. Create it first, with
   `ansible.builtin.file` and `state: directory`.
2. Without `remote_src: true`, `src:` is looked up on the control node. The
   archive is on db1: add `remote_src: true`.
3. A URL only works with `remote_src: true`. The managed node then downloads the
   archive itself, without going through the control node.

</details>

## Exercise 7: exclude a file

This playbook must produce two archives without `c.txt`:

```yaml
---
- name: Exclure une note
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Archiver sans c.txt, avec exclude_path
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/sans-c-1.tar.gz
        format: gz
        mode: "0644"
        exclude_path:
          - /srv/atelier/notes/c.txt

    - name: Archiver sans c.txt, avec exclusion_patterns
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/sans-c-2.tar.gz
        format: gz
        mode: "0644"
        exclusion_patterns:
          - c.txt
```

Run it, then list both archives with `tar tzf`. Which one still holds `c.txt`?

<details><summary>Answer</summary>

`sans-c-1.tar.gz` still holds `a.txt`, `b.txt` and `c.txt`. `sans-c-2.tar.gz`
only holds `a.txt` and `b.txt`.

`exclude_path` removes paths from the list given to `path:`, or from what a
wildcard expands to. It does not look at the files found while walking a
directory. With `path: /srv/atelier/notes/*`, the same `exclude_path` would have
worked. `exclusion_patterns` applies to the files found in the directory.

</details>

## Cleanup

```yaml
---
- name: Nettoyer l'atelier
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer l'atelier de db1
      ansible.builtin.file:
        path: /srv/atelier
        state: absent

    - name: Retirer l'archive rapatriée
      ansible.builtin.file:
        path: "{{ playbook_dir }}/files"
        state: absent
      delegate_to: localhost
      become: false
```

`delegate_to: localhost` runs the second task on the control node, where the
archive was brought back. `dsoxlab clean modules-fichiers-archive-unarchive`
also removes `/srv/atelier` from db1.

## Questions

1. You deploy an application shipped as `monapp-2.1.tar.gz`, with every file
   under `monapp-2.1/`. You want `/opt/monapp/bin/monapp`. Which `dest:` and
   `extra_opts:` do you choose?
2. You move from `monapp-2.1.tar.gz` to `monapp-2.2.tar.gz`, with
   `creates: /opt/monapp/bin/monapp` in the task. What happens?
3. To bring a whole directory of db1 back to the control node, why chain
   `archive` then `fetch` rather than a single `fetch`?

## Final challenge

See [`challenge/README.md`](challenge/README.md).

## Going further

- `format: xz` compresses better than `gz`, but more slowly.
- `remove: true` deletes the sources after archiving: useful for log rotation,
  dangerous elsewhere.
- `list_files: true` on `unarchive` adds to the task result the list of files
  contained in the archive.
- Lint:

  ```bash
  ansible-lint labs/modules-fichiers/archive-unarchive/challenge/solution.yml
  ```
