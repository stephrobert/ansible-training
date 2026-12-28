# The same project, two machines, two results

## The situation

The deployment worked in July and fails today, on the same commit. Nothing in
the repository changed: roles are installed by name only, so they are downloaded
from Galaxy, which suffered a security incident: nothing guarantees the content
it serves. Your laptop, the CI
runner and the colleague who joined last week may not be running the same code.

Your mission, from the lab directory:

1. Declare the project's dependencies in **a single** `requirements.yml`, with a
   `roles:` list and a `collections:` list.
2. Pull **every** role and **every** collection from its author's Git
   repository, pinned to a **full commit**. No entry comes from Galaxy.
3. Give each role the name playbooks call, not the name of its repository.
4. Install without fetching any dependency from Galaxy, and prove on disk that
   each role is at the declared commit.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/ (in French)

## 🎯 Challenge: roles and collections from Git

### ✅ Mission

1. **Write** `labs/galaxy/installer-roles/requirements.yml` (shipped as a
   skeleton):

   | Expectation | Detail |
   | --- | --- |
   | `roles:` | at least 2 roles, each with `src` (Git URL), `scm: git`, `name` and `version` = full commit |
   | Chosen name | at least one role whose `name` differs from its repository name |
   | `collections:` | at least 1 collection with `type: git`, `version` = full commit |
   | Galaxy | no entry |

2. **Install** that file into the lab (network to GitHub required): roles into
   `challenge/deps/roles/`, collections into `challenge/deps/collections/`, with
   `--no-deps`.

### 🧪 What the tests check

- the file holds both lists, no entry comes from Galaxy, every role and every
  collection is pinned to a commit;
- each role is installed in `challenge/deps/roles/<name>/`, and its
  `meta/.galaxy_install_info` holds the declared commit;
- the renamed role sits under its `name`, not under its repository's name;
- `challenge/deps/roles/` holds only the declared roles;
- the collections are installed in `challenge/deps/collections/`.

### 🧩 Stuck?

```bash
dsoxlab hint galaxy-installer-roles
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧪 Validation

```bash
pytest -v labs/galaxy/installer-roles/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean galaxy-installer-roles
```

### 💡 Going further

- Change a role's commit, reinstall, and check what is really on disk.
- Vendor `challenge/deps/` or not: what does each choice protect?
