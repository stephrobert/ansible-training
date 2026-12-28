# Discover Ansible collections (FQCN, structure, `ansible-galaxy`)

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If it fails, run `mise install && dsoxlab provision` at the repo root.

## 🧠 Recap

🔗 [**Discover Ansible collections**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/collections/)

A **collection** bundles **modules**, **plugins** (filter, lookup,
inventory…), and sometimes **roles**, **playbooks** and documentation.

Every resource is named with an **FQCN** (Fully Qualified Collection Name):
**`namespace.collection.plugin`**. Examples: `ansible.builtin.copy`,
`community.general.archive`. The `ansible-lint` rule `fqcn` flags any module
called by its short name.

This lab explores collections that are **already installed**: where they are,
what they declare, how they are laid out, and how to find a module. It installs
nothing from Galaxy: the public server suffered a security incident in
December 2026, and nothing guarantees the content it serves
([the post](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **List** installed collections and where they live
   (`ansible-galaxy collection list`).
2. **Read** the metadata of an installed collection (`MANIFEST.json`).
3. **Recognize** its layout: `plugins/`, `meta/runtime.yml`, `roles/`.
4. **Read** `requires_ansible` and the redirects in `meta/runtime.yml`.
5. **Find** a module and its FQCN with `ansible-doc`.
6. **Tell apart** a standalone role from a role shipped in a collection.

## 🔧 Preparation

The lab repository's collections are declared in its `requirements.yml`, each
one from its Git repository, at a commit. If you have not done it yet, install
them at the repository root:

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
```

They are installed in `~/.ansible/collections/ansible_collections/`. The
exercises run on your workstation, in a working folder:

```bash
mkdir -p ~/demo-collections && cd ~/demo-collections
```

## 📚 Exercise 1: list installed collections

```bash
ansible-galaxy collection list
```

Excerpt:

```text
# /home/<you>/.ansible/collections/ansible_collections
Collection        Version
----------------- -------
ansible.posix     2.2.2
community.general 11.4.7
```

Each block starts with a path: the command walks every folder where Ansible
looks for collections, and lists their content folder by folder.

**Your turn.** Does your output have several blocks? If the same collection
shows up in two blocks, which one does Ansible load?

<details><summary>Answer</summary>

The one in the first folder, in the order of `collections_path` (the
`ANSIBLE_COLLECTIONS_PATH` variable, or the `collections_path` setting in
`ansible.cfg`). The others are ignored, even if their version is newer.

</details>

## 📚 Exercise 2: read a collection's metadata

Some tutorials use `ansible-galaxy collection info`. That command does not
exist:

```text
ansible-galaxy collection: error: argument COLLECTION_ACTION: invalid choice: 'info' (choose from download, init, build, publish, install, list, verify)
```

For a single collection, `list` accepts its name:

```bash
ansible-galaxy collection list community.general
```

```text
# /home/<you>/.ansible/collections/ansible_collections
Collection        Version
----------------- -------
community.general 11.4.7
```

The rest is on disk. An installed collection carries a `MANIFEST.json`, written
when it was built:

```bash
cd ~/.ansible/collections/ansible_collections/community/general
head -22 MANIFEST.json
```

```text
{
 "collection_info": {
  "namespace": "community",
  "name": "general",
  "version": "11.4.7",
  "authors": [
   "Ansible (https://github.com/ansible)"
  ],
  "readme": "README.md",
  "tags": [
   "community"
  ],
  "description": "The community.general collection is a part of the Ansible package and includes many modules and plugins supported by Ansible community which are not part of more specialized community collections.",
  "license": [],
  "license_file": "COPYING",
  "dependencies": {},
  "repository": "https://github.com/ansible-collections/community.general",
  "documentation": "https://docs.ansible.com/projects/ansible/latest/collections/community/general/",
  "homepage": "https://github.com/ansible-collections/community.general",
  "issues": "https://github.com/ansible-collections/community.general/issues"
 },
```

| Field | Purpose |
| --- | --- |
| `namespace`, `name` | the first two parts of the FQCN |
| `version` | the version declared by the author |
| `dependencies` | the required collections, with their version constraints |
| `repository` | the source Git repository |

**Your turn.** Look for a `galaxy.yml` in this folder with `ls galaxy.yml`.
Why is it not there?

<details><summary>Answer</summary>

`ls` answers `No such file or directory`. `galaxy.yml` is the author's file, in
the source repository. `ansible-galaxy collection build` reads it and writes
`MANIFEST.json` (the metadata) and `FILES.json` (each file's checksum) instead.
That built version is what gets installed.

</details>

## 📚 Exercise 3: the internal layout

Still in the `community.general` folder:

```bash
ls
ls plugins
```

```text
action
become
cache
callback
connection
doc_fragments
filter
inventory
lookup
modules
module_utils
plugin_utils
test
```

Each plugin type has its subfolder in `plugins/`: modules in
`plugins/modules/`, Jinja2 filters in `plugins/filter/`, and so on.

**Your turn.** A collection's roles and playbooks live in `roles/` and
`playbooks/`, next to `plugins/`. What do `ls roles` and `ls playbooks` give
here?

<details><summary>Answer</summary>

`No such file or directory`, twice: `community.general` 11.4.7 ships no role and
no playbook, only plugins. Both folders are optional.

</details>

## 📚 Exercise 4: `meta/runtime.yml`

```bash
head -12 meta/runtime.yml
```

```text
---
# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later
requires_ansible: '>=2.16.0'
action_groups:
  consul:
    - consul_agent_check
    - consul_agent_service
    - consul_auth_method
    - consul_binding_rule
```

`requires_ansible` declares the ansible-core versions the collection supports:
here, 2.16 and later.

Further down, `plugin_routing` says what to do with an old module name:

```bash
grep -n -B1 "redirect: community.general.say" meta/runtime.yml
```

```text
95-    osx_say:
96:      redirect: community.general.say
```

A playbook that still calls `community.general.osx_say` actually runs
`community.general.say`.

**Your turn.** Count the redirects with `grep -c "redirect:" meta/runtime.yml`.
Do they all point to `community.general`?

<details><summary>Answer</summary>

143 `redirect:` lines. No: some send to another collection, for example
`redirect: community.docker.docker` or `redirect: community.okd.oc`. The module
left `community.general`, and the playbook then needs that other collection to
run.

</details>

## 📚 Exercise 5: find a module and its FQCN

Go back to your working folder, and save the collection's module list to a
file:

```bash
cd ~/demo-collections
ansible-doc -l community.general > liste.txt
grep -i archive liste.txt
```

```text
community.general.archive                                  Creates a compre...
```

The first word on the line is the FQCN. The module's documentation:

```bash
ansible-doc community.general.archive > doc.txt
head -5 doc.txt
```

```text
> MODULE community.general.archive (/home/<you>/.ansible/collections/ansible_collections/community/general/plugins/modules/archive.py)

  Creates or extends an archive.
  The source and archive are on the target host, and the archive `is
  not` copied to the controller host.
```

`ansible-doc` reads the **installed** collection: the documentation it shows is
the one for the version your playbooks will use.

**Your turn.** How many lines does `liste.txt` have (`wc -l liste.txt`)? Find
the FQCN of the module that manages the `sudoers` file.

<details><summary>Answer</summary>

575 lines, one per module. `grep -i sudoers liste.txt` gives:

```text
community.general.sudoers                                  Manage sudoers f...
```

The FQCN is `community.general.sudoers`.

</details>

## 📚 Exercise 6: standalone role or role in a collection

| Type | Installation | Call in a playbook |
| --- | --- | --- |
| **Standalone role** | `ansible-galaxy role install` from its Git repository, at a commit | `roles: [geerlingguy.docker]` |
| **Role in a collection** | with its collection | `roles: [<namespace>.<collection>.<role>]` |

A collection's roles are listed with `ansible-doc`:

```bash
ansible-doc -t role -l community.general
```

The command prints nothing and exits with 0: as seen in exercise 3, this
collection ships no role.

## 🧹 Cleanup

```bash
cd ~ && rm -rf ~/demo-collections
```

## 🔍 Observations to note

- **FQCN** = `namespace.collection.plugin`.
- `ansible-galaxy collection list [<name>]` lists installed collections, folder
  by folder. `collection info` does not exist.
- An installed collection carries `MANIFEST.json` and `FILES.json`, not
  `galaxy.yml`.
- `plugins/` stores each plugin type in its own subfolder. `roles/` and
  `playbooks/` are optional.
- `meta/runtime.yml`: `requires_ansible` and the redirects of old names.
- `ansible-doc` documents the installed version.

## 🤔 Reflection questions

1. What happens if **two versions** of `community.general` are installed in
   different paths?
2. A redirect sends an old module to another collection. What must you add to
   the project's `requirements.yml`?
3. How do you find **all** the dependencies of a given collection?
4. What is **`build_ignore:`** for in `galaxy.yml`? (Hint: keep `.git/`,
   `.venv/` and test secrets out of the built archive).

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md): produce an inventory file of
the installed collections, with **their versions**, dropped on `db1.lab`.

## 💡 Going further

- The `collections/requirements` lab: a `requirements.yml` from Git, by commit.
- `ansible-galaxy collection init`: create **your own collection**.
- `ansible-galaxy collection verify --offline`: check that no installed file has
  changed since the install.

## 🔍 Lint with `ansible-lint`

```bash
ansible-lint labs/collections/decouvrir/challenge/solution.yml
ansible-lint --profile production labs/collections/decouvrir/challenge/solution.yml
```

> 💡 **Tip**: the **`fqcn`** ansible-lint rule flags any module used without its
> FQCN.
