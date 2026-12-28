# The test suite that passes on a lie

## The situation

Your Molecule scenario is green, and it proves almost nothing. The instance
starts bare, so the role installs its own prerequisites and the test never
exercises the real starting state. The run pulls no collections, so it passes
locally and explodes in CI. Nobody knows which task eats the four minutes. And
the cycle's sequence is written nowhere: nothing stops someone from removing
idempotence one day to let through a role that changes something on every pass.
A green suite that cannot fail is decoration.

Your mission, from the project directory:

1. Pre-condition the instance before the role runs, so the test starts from the
   state a real host would be in, and declare the collections the
   scenario needs instead of relying on what happens to be installed.
2. Give each instance its own variables, so the scenario stops assuming every
   platform is identical.
3. Write the cycle's step order explicitly, keeping the **idempotence** step
   in it: the suite must be able to catch a role that never settles.
4. Turn on task timing, and name the slowest step.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-installation-config/ (in French)

## 🎯 Challenge: enrich the Molecule configuration

### ✅ Mission

The `webserver` role is shipped in `roles/`. It installs nginx, makes it
listen on the `webserver_listen_port` port (80 by default) and opens that
port in firewalld. `converge.yml`, `verify.yml`, `create.yml` and
`destroy.yml` are provided. `verify.yml` checks that nginx is installed and
listens on **8080**, with the `ss` command.

`molecule/default/molecule.yml` is shipped with `???` to replace. The rest
is yours to write:

| Item | Expectation |
| --- | --- |
| `molecule/default/prepare.yml` | to create: install and start firewalld, which the role needs, and install `iproute`, which gives `verify.yml` the `ss` command. The image has neither |
| `molecule/default/requirements.yml` | to create: the collections the scenario depends on, `ansible.posix` for the role and `containers.podman` for `create.yml`, each from its Git repository (`type: git`) and pinned to a full commit |
| `molecule.yml`: `dependency` | `options.requirements-file` points to your `requirements.yml`, and `options.no-deps` is `true` |
| `molecule.yml`: `host_vars` | `webserver_listen_port: 8080` for the `instance-alma10` instance |
| `molecule.yml`: `test_sequence` | a sequence under `scenario:` that holds at least `prepare`, `converge`, `idempotence` and `verify` |
| `molecule.yml`: callbacks | `callbacks_enabled` with `profile_tasks` and `timer`, and a `result_format` |
| everything | `molecule test` passes end to end |

### 🧩 Stuck?

```bash
dsoxlab hint molecule-installation-config
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧪 Validation

From `labs/molecule/installation-config/`, first run the full cycle, then
find the slowest task in the `profile_tasks` ranking:

```bash
molecule test
```

Then have the lab checked:

```bash
dsoxlab check molecule-installation-config
```

The check reads your files without creating an instance: `requirements.yml`
in Git on commits, `no-deps`, a non-empty `prepare.yml`, `requirements-file`, port 8080 in
`host_vars`, the sequence and the callbacks. It then runs
`molecule syntax`. `molecule test` is what proves the scenario really works.

### 🧹 Reset

```bash
dsoxlab clean molecule-installation-config
```

### 💡 Going further

- `molecule test --destroy=never` keeps the instance at the end, to inspect
  it with `molecule login`.
- The molecule/tdd-cycle lab develops a role by writing the tests first.
