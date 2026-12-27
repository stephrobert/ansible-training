# Version and publish a role: SemVer, Git tags, Galaxy

> 💡 Prerequisites: Ansible installed, `git` installed and configured
> (`user.name`, `user.email`). No VM needed.

## 🧠 Reminder

🔗 [**Versioning and publishing an Ansible role**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/versionner-publier/)

Publishing a role means promising your users that the version number tells
them something. Four pieces keep that promise:

- a **SemVer** number `MAJOR.MINOR.PATCH`;
- a **`CHANGELOG.md`** that says what changed in each version;
- an **annotated Git tag** `vX.Y.Z` on the published commit;
- for a collection, a **`galaxy.yml`** whose version matches the tag, since
  it is what names the archive.

## 🎯 Objectives

By the end of this course, you will know how to:

1. Pick the number to increase from the kind of change.
2. Write a `CHANGELOG.md` in the Keep a Changelog format.
3. Create an annotated tag and tell it from a lightweight tag.
4. Create a collection, put a role in it, align its version and build its archive.
5. Write a release script that can run again without errors.
6. Pin a role by its tag on the consumer side.

## 🔧 Setup

```bash
git --version
ansible-galaxy --version
```

Everything happens in an `essai/` folder, from the lab folder:

```bash
cd labs/galaxy/versionner-publier
mkdir essai
cd essai
```

The exercises use a `horloge` role and a `demo.outils` collection, separate
from the challenge's `webserver` role and `acme.webstack` collection.

## 📚 Exercise 1: which number to increase

| Number | When | Example |
| --- | --- | --- |
| MAJOR (1.4.2 → 2.0.0) | a user must change their code to upgrade | a variable renamed or removed |
| MINOR (1.4.2 → 1.5.0) | compatible addition: old code works unchanged | a new variable, with a default that keeps the old behavior |
| PATCH (1.4.2 → 1.4.3) | fix that does not change what the role accepts | a handler that fired twice |

When MINOR increases, PATCH goes back to 0. When MAJOR increases, the other
two go back to 0.

**Your turn:** the role is at 1.4.2. Give the next version for each change,
on its own:

1. The role accepts a new `horloge_serveurs` variable, empty by default.
2. The `horloge_tz` variable is renamed `horloge_fuseau`.
3. The template did not write the last line of the configuration file.
4. The Debian 11 platform is no longer supported.

Answers: 1.5.0, 2.0.0, 1.4.3, 2.0.0. Dropping a platform breaks the users
who rely on it, so it is a major.

## 📚 Exercise 2: a repository and its CHANGELOG

Create a Git repository with a role in it:

```bash
git init depot
cd depot
ansible-galaxy role init horloge
```

```text
- Role horloge was created successfully
```

**Your turn:** create `CHANGELOG.md` at the root of the repository, in the
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format:

- a `# Changelog` title;
- two versions, the newest first: `## [0.2.0] - <date>` then
  `## [0.1.0] - <date>`;
- under each version, `### Added`, `### Changed` or `### Fixed` sections,
  one line per change. Put at least one `### Added` and one `### Fixed` in
  0.2.0.

Commit:

```bash
git add .
git commit -m "horloge 0.2.0"
git log --oneline
```

A reader upgrading from 0.1.0 to 0.2.0 reads the 0.2.0 sections and knows
whether they must change anything on their side.

## 📚 Exercise 3: lightweight tag, annotated tag

First create a lightweight tag and look at what it is:

```bash
git tag v0.1.0
git cat-file -t v0.1.0
```

```text
commit
```

A lightweight tag is just a name on a commit: no author, no date, no
message. Remove it:

```bash
git tag -d v0.1.0
```

**Your turn:** create an annotated tag `v0.2.0`, with `-a` and a message
through `-m`. Then check:

```bash
git cat-file -t v0.2.0
git show --no-patch v0.2.0
```

`git cat-file` answers `tag`: it is an object of its own, carrying its
author, date and message.

```text
tag v0.2.0
Tagger: Apprenant <apprenant@example.com>
Date:   ...

horloge 0.2.0 : fuseau configurable
```

A tag is created only once. Running the same command again gives:

```text
fatal: tag 'v0.2.0' already exists
```

## 📚 Exercise 4: a collection and its archive

A collection is published as an archive, built from its `galaxy.yml`. Go
back to `essai/` and create one:

```bash
cd ..
ansible-galaxy collection init demo.outils
grep -E "^(namespace|name|version):" demo/outils/galaxy.yml
```

```text
namespace: demo
name: outils
version: 1.0.0
```

Build the archive into a `dist/` folder:

```bash
ansible-galaxy collection build demo/outils --output-path dist
```

```text
Created collection for demo.outils at .../essai/dist/demo-outils-1.0.0.tar.gz
```

The archive name comes from `namespace`, `name` and `version`. It says
1.0.0, while your tag says 0.2.0.

**Your turn:** set `version: 0.2.0` in `demo/outils/galaxy.yml`, then build
again. `dist/` now holds `demo-outils-0.2.0.tar.gz`.

Run the same build again:

```text
[ERROR]: The file '.../essai/dist/demo-outils-0.2.0.tar.gz' already exists. You can use --force to re-create the collection artifact.
```

`--force` replaces the archive. An archive already published cannot be
replaced: you publish a new version.

Look at what the archive contains:

```bash
tar tzf dist/demo-outils-0.2.0.tar.gz
```

```text
MANIFEST.json
FILES.json
meta/
meta/runtime.yml
roles/
docs/
plugins/
plugins/README.md
README.md
```

The `roles/` folder is empty: the collection does not publish any role yet.
A role goes into a collection when you copy it into its `roles/` folder.

**Your turn:** copy the `horloge` role from the repository into
`demo/outils/roles/`, build again with `--force`, then look for
`horloge/tasks` in the list `tar tzf` gives. You must see
`roles/horloge/tasks/main.yml`.

## 📚 Exercise 5: a release script that runs again

The challenge asks for a script that redoes the whole release. Such a script
must run again: you rerun it after every fix.

Copy the CHANGELOG from exercise 2 as a template:

```bash
cp depot/CHANGELOG.md CHANGELOG.modele
```

Create `release.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
mkdir -p travail
git init -q travail/depot
cp CHANGELOG.modele travail/depot/CHANGELOG.md
git -C travail/depot add CHANGELOG.md
git -C travail/depot commit -q -m "release 0.2.0"
git -C travail/depot tag -a v0.2.0 -m "release 0.2.0"
echo "tag posé : $(git -C travail/depot describe)"
```

`set -euo pipefail` stops the script at the first failing command, instead
of carrying on from a wrong state. `git -C <folder>` runs git in that folder
without `cd`.

Run it twice:

```bash
bash release.sh
bash release.sh
```

The first run prints `tag posé : v0.2.0`. The second stops, with `master` or
`main` depending on your Git configuration:

```text
On branch master
nothing to commit, working tree clean
```

The repository from the first run is still there: nothing to commit, and the
tag would already exist.

**Your turn:** before `mkdir -p travail`, add a line that removes
`travail/`. Run the script twice again: both print `tag posé : v0.2.0`.

## 📚 Exercise 6: pin a role by its tag

A project that uses your role declares it in a `requirements.yml`. For a
role taken from a Git repository, `version` is a Git reference: a tag, a
branch or a commit.

Create `requirements.yml` in `essai/`, with the absolute path of your
repository (`pwd` gives it):

```yaml
---
roles:
  - name: horloge
    src: git+file:///path/to/essai/depot
    version: v0.2.0
```

```bash
ansible-galaxy role install -r requirements.yml -p roles_installes
```

```text
- extracting horloge to .../essai/roles_installes/horloge
- horloge (v0.2.0) was installed successfully
```

Now replace `v0.2.0` with a range, `">=0.1.0,<1.0.0"`, and install into
another folder, `-p roles_installes2`:

```text
[WARNING]: - horloge was NOT installed successfully: - command /usr/bin/git checkout >=0.1.0,<1.0.0 failed in directory ... - error: pathspec '>=0.1.0,<1.0.0' did not match any file(s) known to git
```

For a role, `version` is passed as is to `git checkout`: a range means
nothing there. Version ranges are for collections installed from a Galaxy
server, for example `version: ">=1.2.0,<2.0.0"` in the `collections:`
section.

## 📤 Publishing on Galaxy

Publishing needs an account on galaxy.ansible.com and an API key, from
https://galaxy.ansible.com/ui/token. This course publishes nothing, but here
are the two commands:

- a collection: `ansible-galaxy collection publish dist/demo-outils-0.2.0.tar.gz --token <key>`;
- a role, imported from its GitHub repository:
  `ansible-galaxy role import --token <key> <github_account> <repo>`.

In CI, the key comes from a secret, never from the repository. The ci/gitlab
lab shows a publishing job that only runs on a tag.

## 🧹 Cleanup

```bash
cd ..
rm -rf essai
```

`rm -rf` rather than `rm -r`: Git's internal files are read-only, and
`rm -r` would ask for confirmation on each one.

## 🔍 Things to note

- The number that increases tells the user whether they must change their
  code.
- `git cat-file -t` tells an annotated tag (`tag`) from a lightweight one
  (`commit`).
- A collection archive takes its version from `galaxy.yml`, not from the
  tag: aligning them is your job.
- A release script starts from an empty folder so it can run again.
- A role is pinned by an exact Git reference, a collection can be pinned by
  a range.

## 🤔 Questions

1. Your tag says `v1.3.0` and your archive `acme-webstack-1.2.0.tar.gz`.
   Which file did you forget to change?
2. A user pins `version: v1.2.0` on your role. You publish `v1.2.1`, which
   fixes a bug. What must they do to get it?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- `PUBLISH.md`, at the root of the lab, sums up the publishing procedure.
- A pre-release version is written `1.3.0-rc.1` in SemVer.
