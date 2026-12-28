# `requirements.yml`: install roles from Git, by commit

> 💡 **Landing on this lab without doing the previous ones?**
> Prerequisites: Ansible installed and access to GitHub. No VMs needed (purely
> local lab).

## 🧠 Reminder

🔗 [**Install roles with requirements.yml**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/)

An Ansible project declares the roles and collections it depends on in a
`requirements.yml` file, with two lists: `roles:` and `collections:`.

A role declared by its name only (`geerlingguy.firewall`) is downloaded from the
public Galaxy server. This lab never uses it: Galaxy suffered a security
incident in December 2026, and nothing guarantees the content it serves
([the post](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).
Here, every role comes from its author's Git repository, pinned to a
**commit**.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Declare a role from Git: `src`, `scm`, `name` and `version`.
2. Read on disk the commit of an installed role.
3. Change the commit of a role that is already installed.
4. Install without fetching any dependency from Galaxy (`--no-deps`).
5. Install a file that holds both roles and collections.

## 🔧 Setup

The exercises run in a working folder on your workstation:

```bash
mkdir -p ~/demo-roles && cd ~/demo-roles
export ANSIBLE_ROLES_PATH=$PWD/roles
export ANSIBLE_COLLECTIONS_PATH=$PWD/collections
```

These two variables tell Ansible where to look for roles and collections, and
`ansible-galaxy install` installs there when you give it no other path.

## 📚 Exercise 1: what goes to Galaxy

```yaml
roles:
  - name: geerlingguy.firewall
    version: 2.8.0
```

This entry has no `src:`. `ansible-galaxy` therefore looks up
`geerlingguy.firewall` on the Galaxy server and downloads whatever archive the
server gives it for version `2.8.0`.

**Your turn.** Without installing anything: who decides what is inside that
archive? What do you check on your side before running it on your servers with
`become: true`?

<details><summary>Answer</summary>

The Galaxy server decides, and for the same version it can serve a different
archive from one day to the next: nothing in the file pins its content. On your
side, you can only check what you have pinned. Hence the rest of the lab: a Git
source, at a commit, that you read before installing it.

</details>

## 📚 Exercise 2: find the commit of a version

geerlingguy's roles live in repositories named `ansible-role-<name>`.
`git ls-remote` reads a tag without cloning anything:

```bash
git ls-remote https://github.com/geerlingguy/ansible-role-firewall.git 'refs/tags/2.8.0*'
```

```text
39abac594b4540d6aa36ccf0d59f0623441c6e40	refs/tags/2.8.0
```

A single line: the tag points straight at commit `39abac59…`.

**Your turn.** Find the commit of version `3.1.2` of the `pip` role
(repository `ansible-role-pip`).

<details><summary>Answer</summary>

```text
efe631ae41bb42864b9e1516e15e09c9a6f6e58e	refs/tags/3.1.2
```

</details>

## 📚 Exercise 3: a role from Git

Create `requirements.yml`:

```yaml
---
roles:
  # geerlingguy.firewall 2.8.0
  - name: geerlingguy.firewall
    src: https://github.com/geerlingguy/ansible-role-firewall.git
    scm: git
    version: 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

| Field | Purpose |
| --- | --- |
| `src` | the Git repository URL |
| `scm: git` | clone with Git |
| `name` | the name of the installed folder, the one playbooks call |
| `version` | the full commit, 40 characters |

```bash
ansible-galaxy role install -r requirements.yml -p roles --no-deps
ansible-galaxy role list
```

```text
- extracting geerlingguy.firewall to /home/<you>/demo-roles/roles/geerlingguy.firewall
- geerlingguy.firewall (39abac594b4540d6aa36ccf0d59f0623441c6e40) was installed successfully
```

```text
# /home/<you>/demo-roles/roles
- geerlingguy.firewall, 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

The installed commit is also written inside the role:

```bash
cat roles/geerlingguy.firewall/meta/.galaxy_install_info
```

```text
install_date: "..."
version: 39abac594b4540d6aa36ccf0d59f0623441c6e40
```

**Your turn.** In a second file `sans-nom.yml`, declare the `pip` role at the
commit found in exercise 2, **without** the `name:` line. Install it with
`-p essai`, then list `essai/`. Under which name would a playbook have to call
it?

<details><summary>Answer</summary>

```text
- extracting ansible-role-pip to /home/<you>/demo-roles/essai/ansible-role-pip
```

Without `name:`, the folder takes the repository's name: `ansible-role-pip`. A
playbook would have to write `role: ansible-role-pip`. With
`name: geerlingguy.pip`, both the folder and the call become `geerlingguy.pip`.

</details>

## 📚 Exercise 4: what `scm: git` is for

**Your turn.** Remove the `scm: git` line from your `pip` entry and reinstall
into `essai2/`. What happens?

<details><summary>Answer</summary>

The install still works. For an `http` URL on `github.com`, ansible-core adds
`git+` by itself and clones the repository. That rule applies **to github.com
only**: on a company GitLab or any other server, a URL without `scm: git` is
treated as an archive to download, and the install fails with exit code 1. For
example, with a gitlab.com repository:

```text
- downloading role from https://gitlab.com/<group>/<repo>.git
[WARNING]: - demo.gitlab was NOT installed successfully: the downloaded file does not appear to be a valid tar archive.
```

So always write `scm: git`: the file then works whatever the host.

</details>

## 📚 Exercise 5: change the commit of an installed role

Move `geerlingguy.firewall` to version `2.7.0`, commit
`404faf0f87d673161544baa0d2623295d33737be` (update the comment too), then run
the install from exercise 3 again.

```text
[WARNING]: - geerlingguy.firewall (39abac594b4540d6aa36ccf0d59f0623441c6e40) is already installed - use --force to change version to 404faf0f87d673161544baa0d2623295d33737be
```

The command exits with code 0, but the disk did not change: the role is still at
commit `39abac59…`.

**Your turn.** Run it again with `--force`, then check the installed commit with
`ansible-galaxy role list`.

<details><summary>Answer</summary>

```text
- changing role geerlingguy.firewall from 39abac594b4540d6aa36ccf0d59f0623441c6e40 to 404faf0f87d673161544baa0d2623295d33737be
```

```text
- geerlingguy.firewall, 404faf0f87d673161544baa0d2623295d33737be
```

A CI script that only looks at the exit code does not see that the old role
stayed. After changing a commit, check what is installed.

</details>

## 📚 Exercise 6: a role's dependencies

A role declares its dependencies in `meta/main.yml`:

```bash
grep -A2 '^dependencies' roles/geerlingguy.firewall/meta/main.yml
```

```text
dependencies: []
galaxy_info:
```

This role has none. When a role declares some by name, for example
`dependencies: [acme.base]`, `ansible-galaxy` fetches `acme.base` **from
Galaxy**, even though the role itself comes from Git. `--no-deps` prevents that:
nothing gets installed unless it is written in `requirements.yml`.

**Your turn.** Why do you still need to read each role's `meta/main.yml` before
installing with `--no-deps`?

<details><summary>Answer</summary>

`--no-deps` does not install the dependencies, but the role still needs them to
work. A declared dependency that is missing makes the playbook fail
before its first task, with exit code 1:
`[ERROR]: The role 'acme.base' was not found in: …`.
So you spot it in `meta/main.yml`, audit it, then add it yourself to
`requirements.yml`, from Git, at a commit.

</details>

## 📚 Exercise 7: one file, two lists

Add a collection at the end of `requirements.yml`:

```yaml
collections:
  # community.crypto 3.3.0
  - name: https://github.com/ansible-collections/community.crypto.git
    type: git
    version: 15c73c6b721fb577184c44b233bf565a8dd718f1
```

`ansible-galaxy install` (without `role` or `collection`) handles both lists.
Try it first with a path:

```bash
ansible-galaxy install -r requirements.yml -p roles --no-deps
```

```text
[WARNING]: The requirements file '/home/<you>/demo-roles/requirements.yml' contains collections which will be ignored. To install these collections run 'ansible-galaxy collection install -r' or to install both at the same time run 'ansible-galaxy install -r' without a custom install path
```

With `-p`, only the roles are installed: the collection is ignored, and the
command exits with 0.

**Your turn.** Run it again without `-p`. Where do the roles go, where does the
collection go? Check with `ansible-galaxy role list` and
`ansible-galaxy collection list`.

<details><summary>Answer</summary>

Without `-p`, roles go to the first path of `ANSIBLE_ROLES_PATH` and collections
to the first path of `ANSIBLE_COLLECTIONS_PATH`:

```text
# /home/<you>/demo-roles/collections/ansible_collections
Collection       Version
---------------- -------
community.crypto 3.3.0
```

To install each list into a folder of your choice, you need two commands:
`ansible-galaxy role install -p …` and `ansible-galaxy collection install -p …`,
on the same file.

</details>

## 🧹 Cleanup

```bash
cd ~ && rm -rf ~/demo-roles
unset ANSIBLE_ROLES_PATH ANSIBLE_COLLECTIONS_PATH
```

## 🔍 Key takeaways

- A role without `src:` is downloaded from Galaxy.
- A role from Git: `src` (URL), `scm: git`, `name`, `version` = commit.
- Without `name:`, the folder takes the repository's name.
- `meta/.galaxy_install_info` and `ansible-galaxy role list` give the installed
  commit.
- An installed role is not replaced without `--force`, and the command still
  exits with 0.
- `--no-deps`: no dependency from `meta/main.yml` is looked up on Galaxy.
- `ansible-galaxy install -p` ignores the `collections:` list.

## 🤔 Questions to think about

1. Your CI installs roles with `ansible-galaxy role install -r …` on every
   build, into a folder that is never emptied. What happens the day someone
   changes a commit in `requirements.yml`?
2. Vendoring roles (committing them into the project repository) or reinstalling
   them on every build: what does each choice protect?
3. An internal role lives on the company GitLab. What do you write in `src:` and
   `scm:`?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 🔍 Lint with `ansible-lint`

```bash
ansible-lint labs/galaxy/installer-roles/
```
