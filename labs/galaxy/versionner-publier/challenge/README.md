# You renamed a variable and broke four teams

## The situation

Your `webserver` role is used across the company. Last release you renamed an
input variable and shipped it as a bugfix. Four projects broke on their next
run. They had done nothing wrong: they pinned a patch range, because a patch is
supposed to be safe. The problem was in the version number.

This time, the release is prepared properly: a CHANGELOG that says what
changes, an annotated tag on the right commit, and a collection whose archive
carries the same version as the tag.

## 🎯 Challenge: a release script that runs again

### ✅ Mission

Write a `challenge/solution.sh` script that performs the whole release in
`challenge/work/`. Pytest deletes `challenge/work/`, runs your script from the
lab root, then checks the result with Git and the built archive. Everything
stays local: no Galaxy account is needed.

| What the script produces | What is checked |
| --- | --- |
| `challenge/work/repo/` | a Git repository with at least one commit, tracking `CHANGELOG.md` and the `webserver` role copied from `roles/` |
| `CHANGELOG.md` | at least two `## [X.Y.Z]` versions, newest first, an `### Added` section and a `### Changed` or `### Fixed` section |
| a `vX.Y.Z` tag | an **annotated** tag, whose version is the first CHANGELOG entry, set on a commit that contains this entry |
| `challenge/work/dist/` | the `acme-webstack-X.Y.Z.tar.gz` archive of an `acme.webstack` collection, built by `ansible-galaxy collection build`, at the tag's version, and containing the `webserver` role in `roles/` |

Constraints:

- `set -euo pipefail` at the top of the script;
- the script must be able to run again: it starts from an empty
  `challenge/work/`;
- the CHANGELOG content is yours: pytest checks the format and the versions,
  not the text.

If Git has no identity configured on your machine, the script can set it in
the repository with `git -C challenge/work/repo config user.name …` and
`user.email`.

### 🧩 Stuck?

```bash
dsoxlab hint galaxy-versionner-publier
```

Hints are progressive and **cost points**: the first one points you in a
direction, the last one unblocks you.

### 🧪 Validation

First run your script, then look at what it produced:

```bash
bash challenge/solution.sh
git -C challenge/work/repo tag -l
ls challenge/work/dist
```

Then validate:

```bash
dsoxlab check galaxy-versionner-publier
```

### 🧹 Reset

```bash
dsoxlab clean galaxy-versionner-publier
```

### 💡 Going further

- `PUBLISH.md`, at the root of the lab, sums up publishing on Galaxy and
  pinning on the consumer side.
- The ci/gitlab lab shows a publishing job that only runs on a tag.
