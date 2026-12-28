# `ansible-galaxy`: create, build and install without Galaxy

> 💡 **Landing on this lab without doing the previous ones?**
> Prerequisites: Ansible installed. No VMs needed (purely local lab).

## 🧠 Reminder

🔗 [**ansible-galaxy CLI**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-galaxy-cli/)

`ansible-galaxy` manages roles and collections, with two families of
subcommands: `ansible-galaxy role …` and `ansible-galaxy collection …`. Some
work on the disk (create, build, install an archive, list). Others talk to a
Galaxy server (install by name, search, publish).

This lab only uses the first kind. The public Galaxy server suffered a security
incident in December 2026, and nothing guarantees the content it serves
([the post](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)):
nothing is downloaded from it.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Spot the subcommands that talk to a server.
2. Create the skeleton of a role and of a collection (`init`).
3. Build a collection archive (`build`).
4. Install a collection from its archive, without a server.
5. List what is installed and check that no file has changed
   (`verify --offline`).

## 🔧 Setup

The exercises run in a working folder on your workstation:

```bash
mkdir -p ~/demo-galaxy && cd ~/demo-galaxy
ansible-galaxy --version
```

## 📚 Exercise 1: the two families of subcommands

```bash
ansible-galaxy role --help
ansible-galaxy collection --help
```

Excerpt from the second one:

```text
    download         Download collections and their dependencies as a tarball
                     for an offline install.
    init             Initialize new collection with the base structure of a
                     collection.
    build            Build an Ansible collection artifact that can be
                     published to Ansible Galaxy.
    publish          Publish a collection artifact to Ansible Galaxy.
    install          Install collection(s) from file(s), URL(s) or Ansible
                     Galaxy
    list             Show the name and version of each collection installed in
                     the collections_path.
    verify           Compare checksums with the collection(s) found on the
                     server and the installed copy. This does not verify
                     dependencies.
```

**Your turn.** In both lists, spot the subcommands that need a Galaxy server.
Which ones can do without it, depending on what you give them?

<details><summary>Answer</summary>

- Always a server: `role search`, `role info`, `role import`, `role setup`,
  `role delete` and `collection publish`.
- Never: `init`, `build`, `list` and `role remove`.
- Depends on the argument: `install` and `collection download` (a name goes
  to the server, a file, a URL or a Git repository does not), and
  `collection verify` (no server with `--offline`).

</details>

## 📚 Exercise 2: a role skeleton

```bash
ansible-galaxy role init mon_role --init-path roles
ls roles/mon_role
```

```text
- Role mon_role was created successfully
```

```text
defaults
files
handlers
meta
README.md
tasks
templates
tests
vars
```

`--init-path` picks the parent folder. Without it, the role is created in the
current folder.

**Your turn.** Open `roles/mon_role/meta/main.yml`. Which line declares the
role's dependencies, and what is its value?

<details><summary>Answer</summary>

`dependencies: []`: none. A role fills this list when it needs other roles, and
`--no-deps` stops `ansible-galaxy` from fetching them from Galaxy.

</details>

## 📚 Exercise 3: a collection skeleton

```bash
ansible-galaxy collection init monorg.outils --init-path collections
ls collections/monorg/outils
```

```text
docs
galaxy.yml
meta
plugins
README.md
roles
```

The name is written `<namespace>.<name>`, and the folder follows the same split:
`collections/monorg/outils/`. `galaxy.yml` describes the collection:

```bash
grep -E '^(namespace|name|version|readme|dependencies):' collections/monorg/outils/galaxy.yml
```

```text
namespace: monorg
name: outils
version: 1.0.0
readme: README.md
dependencies: {}
```

## 📚 Exercise 4: build the archive

```bash
ansible-galaxy collection build collections/monorg/outils --output-path dist
```

```text
Created collection for monorg.outils at /home/<you>/demo-galaxy/dist/monorg-outils-1.0.0.tar.gz
```

The archive name comes from `galaxy.yml`: `<namespace>-<name>-<version>.tar.gz`.

**Your turn.** Set the version to `1.1.0` in `galaxy.yml`, build again, then run
the exact same command a second time. What happens?

<details><summary>Answer</summary>

The first build creates `monorg-outils-1.1.0.tar.gz` next to 1.0.0. The second
one fails with exit code 1:

```text
[ERROR]: The file '/home/<you>/demo-galaxy/dist/monorg-outils-1.1.0.tar.gz' already exists. You can use --force to re-create the collection artifact.
```

A published archive is not rebuilt under the same number silently: you change
the version, or you force it knowingly.

</details>

## 📚 Exercise 5: install from the archive

```bash
ansible-galaxy collection install dist/monorg-outils-1.1.0.tar.gz -p installees --no-deps
ansible-galaxy collection list -p installees
```

```text
monorg.outils:1.1.0 was installed successfully
```

```text
Collection    Version
------------- -------
monorg.outils 1.1.0
```

With a file path, `install` talks to no server. `--no-deps` makes sure it will
not fetch one for a dependency declared in `galaxy.yml`.

The install also prints two warnings. The first says that `installees/` is not a
path where Ansible looks for collections. The second says that the collection
does not declare `requires_ansible`.

**Your turn.** List `installees/ansible_collections/monorg/outils/`. Which files
were not in the source, in exercise 3?

<details><summary>Answer</summary>

`FILES.json` and `MANIFEST.json`. `build` added them to the archive.
`FILES.json` holds the SHA-256 of each file, and `MANIFEST.json` the SHA-256 of
`FILES.json`.

</details>

## 📚 Exercise 6: check that no file has changed

```bash
ansible-galaxy collection verify --offline monorg.outils -p installees
```

```text
Successfully verified that checksums for 'monorg.outils:1.1.0' are internally consistent with its manifest.
```

`--offline` compares the installed files with the checksums in `FILES.json`,
without a server.

**Your turn.** Add a line to the `README.md` of the installed collection, then
run `verify` again. What does it say, with which exit code? Then restore the
collection.

<details><summary>Answer</summary>

```text
Collection monorg.outils contains modified content in the following files:
    README.md
```

Exit code 1. To go back to the archive's state, reinstall with `--force`:
`verify` passes again.

`verify --offline` proves that the files match the manifest installed with
them. It does not prove that this manifest is the author's: someone who changes
a file and recomputes `FILES.json` and `MANIFEST.json` passes the check.

</details>

## 📚 Exercise 7: publish

`ansible-galaxy collection publish <archive>` sends the archive to a server:
`--server` (or `-s`) names it, `--api-key` (or `--token`) carries the access
key. Without `--server`, it is the public Galaxy server. This lab publishes
nothing. A team that shares its collections publishes them to its own server (an
internal Automation Hub or Galaxy NG), or pulls them from its Git repository
(see the `collections/requirements` lab).

## 🧹 Cleanup

```bash
cd ~ && rm -rf ~/demo-galaxy
```

## 🔍 Key takeaways

- `init`, `build`, `list` and `role remove` talk to no server.
- `install` talks to the server for a **name**, not for a file, a URL or a Git
  repository. `--no-deps` stops it from looking up dependencies there.
- `--init-path`, `--output-path` and `-p` choose where each command writes.
- The archive is named `<namespace>-<name>-<version>.tar.gz`, and `build`
  refuses to overwrite an existing archive without `--force`.
- `verify --offline` checks the installed files against `FILES.json`, not
  against the author.

## 🤔 Questions to think about

1. Your CI builds a collection on every commit, without changing the version in
   `galaxy.yml`. What happens on the second build in the same folder? What
   would `--force` hide?
2. A colleague installs a collection by name "because it's shorter". What then
   decides what gets installed?
3. `verify --offline` is green. What do you know, and what don't you know?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 🔍 Lint with `ansible-lint`

```bash
ansible-lint labs/galaxy/ansible-galaxy-cli/
```
