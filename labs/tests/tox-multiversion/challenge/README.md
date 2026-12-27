# A bug report from a version you never ran

## The situation

An issue lands on your published role: it fails on `ansible-core` 2.19. You
cannot reproduce it, because your machine runs 2.21 and always has. Your users
do not. Some are pinned to an older version by their platform team, others are already on
the newest release, and your single-version test suite has been blind to all of
them. Reproducing this by hand means rebuilding a virtualenv per version, and
nobody on the team will do that twice.

Your mission, from the project directory:

1. Declare an environment **per `ansible-core` version** to support, each one
   isolated and pinning its own version, so the versions can never leak into
   each other.
2. Have every environment run the full Molecule cycle against the same role, so
   "it passes" means the same thing on all of them.
3. Make the whole matrix runnable in a **single command**, and a single version
   targetable on demand when you are chasing one specific failure.
4. Read the outcome: a divergence between environments is a portability bug in
   the role, not a flaky test.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-tox-multiversion/ (in French)

## 🎯 Challenge: write the multi-version tox.ini

### ✅ Mission

The `tox.ini` file at the root of the lab ships as a skeleton. Write the
configuration that tests the `webserver` role against three ansible-core
versions:

1. `envlist` with the `ansible2.{...}` syntax, at least three versions.
2. `[testenv]` runs `molecule test`.
3. One `[testenv:ansible2.X]` section per version, with no dash in the name.
   Each pins its exact ansible-core version (for example
   `ansible-core==2.21.7`) and installs what the scenario uses: `molecule`,
   and `pytest-testinfra` for the testinfra verifier. Pin those two packages
   as well.
4. A `[testenv:lint]` section that runs `yamllint roles/` then
   `ansible-lint roles/`, without starting an instance.

Run `tox` for the whole matrix, and `tox -e lint` for lint. No `-p`: the
environments share the same Molecule instance.

### 🧩 Stuck?

```bash
dsoxlab hint tests-tox-multiversion
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧪 Validation

From `labs/tests/tox-multiversion/`, first run the matrix and lint:

```bash
tox
tox -e lint
```

Allow about one minute per version. Then have the lab checked:

```bash
dsoxlab check tests-tox-multiversion
```

The check reads your `tox.ini`: the environment list, the command, one
distinct exact version per environment, `molecule` in each, and the `lint`
environment. It runs `tox --listenvs`, then `tox -e` on the most recent
version, and requires Molecule to run create, converge, idempotence and
verify there.

### 🧹 Reset

```bash
dsoxlab clean tests-tox-multiversion
```

### 💡 Going further

- Add `{posargs}` to the command (`molecule test {posargs}`), then run
  `tox -e ansible2.21 -- --destroy=never` to keep the instance and inspect it
  with `molecule login`.
- The ci/github-actions and ci/gitlab labs run a version matrix
  in CI.
