# `requirements.yml`: collections from Git, pinned by commit

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. Single prerequisite: the
> lab's 4 VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If not, run `mise install && dsoxlab provision` at the root of the repo.

## 🧠 Reminder

🔗 [**Complete `requirements.yml`**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/)

An Ansible project declares its collections in a `requirements.yml` file. For
each collection, it says **where it comes from** (the `type` field) and **which
exact version** to install (the `version` field).

Without `type`, `ansible-galaxy` downloads the collection from the public Galaxy
server. This lab never uses it: Galaxy suffered a security incident in December
2026, and nothing guarantees the content it serves
([the post](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).
Here, every collection comes from its publisher's Git repository, pinned to a
**commit**. A commit names one exact content: change a single file and its
identifier changes too. A tag, on the other hand, can be moved to another
commit.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Find the commit behind a published version.
2. Declare a collection as `type: git`, pinned to that commit.
3. Install with `--no-deps` and declare dependencies yourself.
4. Add a collection under development with `type: dir`.
5. Install collections inside the project and tell Ansible where to find them.

## 🔧 Setup

The exercises run in a working folder on your workstation:

```bash
mkdir -p ~/demo-requirements && cd ~/demo-requirements
export ANSIBLE_COLLECTIONS_PATH=$PWD/collections
```

`ANSIBLE_COLLECTIONS_PATH` tells Ansible to look for collections in
`collections/` and nowhere else. Without it, `ansible-galaxy` warns that the
install folder is not one of its paths, and `ansible-galaxy collection list`
mixes your collections with the ones in your home.

## 📚 Exercise 1: where `ansible-galaxy` looks by default

`ansible-config dump` prints every setting. Save its output to a file, then
search it for the server lines:

```bash
ansible-config dump > config.txt
grep GALAXY_SERVER config.txt
```

```text
GALAXY_SERVER(default) = https://galaxy.ansible.com
GALAXY_SERVER_LIST(default) = None
GALAXY_SERVER_TIMEOUT(default) = 60
GALAXY_SERVERS:
```

`(default)` marks a value nobody has changed.

An entry without `type` therefore goes to public Galaxy:

```yaml
collections:
  - name: community.crypto      # name only: downloaded from Galaxy
    version: "3.3.0"
```

**Your turn.** Without running any install, answer: does a `3.3.0` version
declared this way guarantee you will get the same files a month from now? Who
decides what is inside the archive you download?

<details><summary>Answer</summary>

No. The `3.3.0` number names whatever the server serves under that name, and
the server decides what is inside the archive. Nothing in the file pins the
files you get. A commit, on the other hand, names a precise content: that is
what the rest of the lab is about.

</details>

## 📚 Exercise 2: find the commit of a version

A published version matches a tag in the collection's Git repository.
`git ls-remote` reads tags without cloning anything:

```bash
git ls-remote https://github.com/ansible-collections/community.crypto.git 'refs/tags/3.3.0*'
```

```text
45fd444894397da3773ce68cc0820f87cfa47d13	refs/tags/3.3.0
15c73c6b721fb577184c44b233bf565a8dd718f1	refs/tags/3.3.0^{}
```

Tag `3.3.0` is an **annotated** tag: a Git object of its own that points to a
commit. The `^{}` line gives that commit. That is the one to keep:
`15c73c6b…`.

**Your turn.** Find the commit of version `8.5.0` of `ansible.netcommon`. Its
tag is named `v8.5.0`, with a `v`. How many lines do you get, and why?

<details><summary>Answer</summary>

A single line:

```text
0636cc712d0e970ecf0a1ae3d8100bf00b02a14c	refs/tags/v8.5.0
```

This tag is **lightweight**: it points straight at the commit, with no
intermediate object. So there is no `^{}` line.

</details>

## 📚 Exercise 3: a first collection from Git

Create `requirements.yml`:

```yaml
---
collections:
  # community.crypto 3.3.0
  - name: https://github.com/ansible-collections/community.crypto.git
    type: git
    version: 15c73c6b721fb577184c44b233bf565a8dd718f1
```

The `version` field takes the full 40-character commit. The comment keeps the
version readable for a human.

```bash
ansible-galaxy collection install -r requirements.yml -p collections --no-deps
ansible-galaxy collection list
```

```text
# /home/<you>/demo-requirements/collections/ansible_collections
Collection       Version
---------------- -------
community.crypto 3.3.0
```

`ansible-galaxy` cloned the repository, checked out the commit, then installed
the collection in `collections/ansible_collections/`.

**Your turn.** Run the same `install` command again. Is the collection
reinstalled? Look at the `Cloning into` and `was installed successfully` lines.

<details><summary>Answer</summary>

Yes: a Git source is cloned and reinstalled on every run. `ansible-galaxy` does
not compare the requested commit with what is already on disk. In a playbook,
you will need a `creates:` so the task does not redo the work.

</details>

**Your turn.** Write `installer.yml`, a playbook that runs this install only
when the collection is not there yet:

```yaml
---
- name: Install the project's collections
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Install from requirements.yml
      ansible.builtin.command:
        cmd: ansible-galaxy collection install -r requirements.yml -p collections --no-deps
        creates: collections/ansible_collections/community/crypto
```

Delete `collections/`, then run it twice in a row with
`ansible-playbook -i localhost, -c local installer.yml`. What does the
`PLAY RECAP` line say each time?

<details><summary>Answer</summary>

```text
localhost                  : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

```text
localhost                  : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

On the second run, the folder named by `creates:` exists: the command is not
run, and the task changes nothing. The trade-off: changing the commit in
`requirements.yml` reinstalls nothing as long as that folder exists.

</details>

## 📚 Exercise 4: dependencies, by hand

Add `ansible.netcommon` to the list, with the commit found in exercise 2:

```yaml
  # ansible.netcommon 8.5.0
  - name: https://github.com/ansible-collections/ansible.netcommon.git
    type: git
    version: 0636cc712d0e970ecf0a1ae3d8100bf00b02a14c
```

Install with `--no-deps`, then read the dependencies it declares:

```bash
ansible-galaxy collection install -r requirements.yml -p collections --no-deps
grep -A2 '"dependencies"' collections/ansible_collections/ansible/netcommon/MANIFEST.json
```

```text
  "dependencies": {
   "ansible.utils": ">=3.0.0"
  },
```

`ansible.netcommon` needs `ansible.utils`. Without `--no-deps`, `ansible-galaxy`
would fetch `ansible.utils` **from Galaxy**, even though every entry in the file
is a Git source. `--no-deps` prevents that: nothing gets installed unless it is
written in `requirements.yml`. In exchange, declaring dependencies is your job.

**Your turn.** Find the commit of version `6.0.2` of `ansible.utils` (tag
`v6.0.2`), add the entry, reinstall, and check that
`ansible-galaxy collection list` shows three collections.

<details><summary>Expected output</summary>

```text
Collection        Version
----------------- -------
ansible.netcommon 8.5.0
ansible.utils     6.0.2
community.crypto  3.3.0
```

</details>

## 📚 Exercise 5: a collection under development

A collection your team is writing is published nowhere. You declare it by its
folder, with `type: dir`. Create one:

```bash
ansible-galaxy collection init demo.notes --init-path dev
```

```text
- Collection demo.notes was created successfully
```

**Your turn.** Add a `type: dir` entry pointing to `dev/demo/notes`, reinstall,
and check that `demo.notes 1.0.0` shows up in the list.

<details><summary>Answer</summary>

```yaml
  # Collection under development, on disk
  - name: dev/demo/notes
    type: dir
```

The install prints a warning:

```text
[WARNING]: demo.notes:1.0.0 does not have requires_ansible metadata.
```

The skeleton does not declare which Ansible versions it supports. The
`requires_ansible` field of `meta/runtime.yml` is where that goes.

</details>

A `type: dir` source is not pinned: it installs whatever is on disk when the
command runs. It is for development. In a delivered project, the collection
moves to its own Git repository and is pinned by commit, like the others.

## 📚 Exercise 6: where Ansible looks for collections

```bash
ansible-doc -t module community.crypto.openssh_keypair > doc.txt
head -3 doc.txt
```

The first line gives the module's path: it is under
`collections/ansible_collections/`, in your folder.

**Your turn.** Run the same command again with
`ANSIBLE_COLLECTIONS_PATH=/nowhere` in front of it. What happens?

<details><summary>Answer</summary>

```text
[WARNING]: community.crypto.openssh_keypair was not found
```

The collection is still on disk, but Ansible only looks in the paths it is
given. In a project, you write that path in `ansible.cfg`:

```ini
[defaults]
collections_path = ./collections
```

</details>

## 🧹 Cleanup

```bash
cd ~ && rm -rf ~/demo-requirements
unset ANSIBLE_COLLECTIONS_PATH
```

## 🔍 Key takeaways

- An entry without `type` is downloaded from public Galaxy.
- `type: git` + a full commit in `version`: the installed content is fixed.
- For an annotated tag, the commit is on the `^{}` line of `git ls-remote`.
- `--no-deps`: nothing is installed unless it is written in `requirements.yml`.
  Dependencies are read in `MANIFEST.json` and declared by hand.
- A Git source is reinstalled on every run.
- `type: dir` installs the state of the disk: for development only.
- `-p` installs inside the project; `ANSIBLE_COLLECTIONS_PATH` or
  `collections_path` tells Ansible where to look.

## 🤔 Questions to think about

1. The owner of a repository can move a Git tag. What does pinning by commit
   protect you from, and what does it not protect you from?
2. A new version of `ansible.netcommon` requires `ansible.utils >= 7`. What
   happens if you only change the `netcommon` commit?
3. How can you update pinned commits without looking them up by hand? (Hint:
   Renovate can track Git dependencies.)

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md): write a `requirements.yml` with
no Galaxy source at all, install it from a playbook, and drop the list of
installed collections on `db1.lab`.

## 💡 Going further

- Create your own collection (init, structure, `galaxy.yml`).
- Test a collection in CI against several ansible-core versions.

## 🔍 Lint with `ansible-lint`

```bash
ansible-lint --profile production labs/collections/requirements/challenge/solution.yml
```
