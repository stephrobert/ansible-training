# A supply-chain audit lands on your project

## The situation

The security team is sweeping every automation repository: the public Galaxy
server suffered a security incident, and nothing guarantees the content it
serves. The question they ask yours is
short: for each collection you install, where does it come from, and which exact
content did you receive? Right now, some come from Galaxy, and another one is
cloned from a Git branch that moves.

Your mission, from your workstation:

1. Declare every collection the project needs in one manifest, **with no Galaxy
   source at all**: Git repositories, plus at least one other kind of source
   (`dir`, `file` or `url`), each with an explicit `type`.
2. **Pin every Git source to a full commit** (40 hexadecimal characters). A tag
   can be moved and a branch moves: only a commit names a fixed content.
3. Install with **`--no-deps`**, so no dependency is looked up on Galaxy, and
   declare the dependencies of the collections you chose yourself.
4. Install them into a **project-local path** rather than the user's home, and
   prove on **db1.lab** what was really installed.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/collections/requirements-yml/ (in French)

## 🎯 Challenge: a `requirements.yml` without Galaxy

### ✅ Objective

Write `labs/collections/requirements/challenge/requirements.yml` and
`challenge/solution.yml`. The playbook installs the collections into
`labs/collections/requirements/local_collections/`, then drops the list of
installed collections on `db1.lab`.

| Element | Expected value |
| --- | --- |
| Target host | `db1.lab` |
| Produced file | `/tmp/lab94-collections.txt` |
| Permissions | `0644`, owner `root` |
| Installed collections | **at least 3** |
| Sources | `type: git` + another one (`dir`, `file` or `url`), **no** Galaxy |
| Pinning | `version:` = full commit for every Git source |
| Install | `ansible-galaxy collection install ... --no-deps` |
| Second run | no change |

### 🧩 Stuck?

```bash
dsoxlab hint collections-requirements
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🚀 Launch

```bash
ansible-playbook labs/collections/requirements/challenge/solution.yml
```

### 🧪 Automated validation

```bash
pytest -v labs/collections/requirements/challenge/tests/
```

The tests check:

- the file on `db1.lab`, its mode, its owner, and at least 3 collections in
  `namespace.name` form;
- that no `requirements.yml` entry comes from Galaxy, that there is a Git source
  and another kind of source, and that every Git source is pinned to a commit;
- that the install passes `--no-deps` and actually filled `local_collections/`;
- that every dependency declared by an installed collection is installed too;
- that a second run of the playbook changes nothing.

### 🧹 Reset

```bash
dsoxlab clean collections-requirements
```

### 💡 Going further

- **Renovate** can track Git dependencies and propose the new commit for each
  published version.
- **`ansible-lint --profile production`**: zero warning expected.
