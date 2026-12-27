# "It works on my machine" is not a test report

## The situation

The `webserver` role passes on your laptop and breaks at your colleague's. Every
review ends the same way: someone claims the role is fine, nobody can prove it,
and the only way to check is to burn a VM and eyeball the result. Before your
team can automate anything, it needs a test harness it can read and trust, and
a shared vocabulary for what "tested" actually means.

Your mission, from the project directory:

1. Open the scenario shipped in `molecule/default/` and account for each of its
   three files: what creates the instance, what applies the role, what asserts
   the result.
2. Identify the **driver** (what the instance runs on), the **platforms** (which
   instances get created) and the **verifier** (who judges the outcome).
3. Walk the full cycle from creation to destruction, and place the
   **idempotence** step: what it re-runs, and what a failure there really means.
4. Confirm the scenario is standard-compliant, not just present.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tdd-molecule-introduction/ (in French)

## 🎯 Challenge: write your first Molecule scenario

### ✅ Mission

The `webserver` role is shipped complete in `roles/`. It installs nginx,
writes its configuration and opens the port in firewalld. The Molecule
scenario is shipped in `molecule/default/`, with two files to write:

- `converge.yml` and `verify.yml` have a play whose `tasks` list is empty:
  completing them is up to you;
- `molecule.yml`, `create.yml`, `destroy.yml` and `prepare.yml` are
  provided. They are the test bench, not the exercise. `prepare.yml`
  installs and starts firewalld, which the role needs and the image lacks.

Your scenario must:

| File | Expectation |
| --- | --- |
| `converge.yml` | apply the `webserver` role with `become: true` |
| `verify.yml` | at least two `ansible.builtin.assert` tasks that prove the state: the nginx package is installed, and `/etc/nginx/nginx.conf` exists |
| everything | pass `molecule test` end to end, idempotence included |

### 🧩 Stuck?

```bash
dsoxlab hint molecule-introduction
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧪 Validation

From `labs/molecule/introduction/`, first run the full cycle:

```bash
molecule test
```

Then have the lab checked:

```bash
dsoxlab check molecule-introduction
```

The check reads your files without creating an instance. It checks that
`converge.yml` applies `webserver` with `become: true`, that `verify.yml`
holds at least two assertions, one of which is about nginx and a package, a
service or a file, then it runs `molecule syntax`. `molecule test` is what
proves the role really works in the instance.

### 🧹 Reset

```bash
dsoxlab clean molecule-introduction
```

### 💡 Going further

- The molecule/installation-config lab enriches the scenario: `prepare.yml`,
  dependencies, test sequence.
- The molecule/tdd-cycle lab develops a role by writing the tests first.
- The molecule/scenarios-multi-distro lab tests a role on several
  distributions.
