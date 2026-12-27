# tox: test a role against several ansible-core versions

> 💡 Prerequisites: tox installed (`pipx install tox`), Molecule and Podman
> installed, and the [Molecule: first scenario](../../molecule/introduction/)
> lab done.

## 🧠 Reminder

🔗 [**Testing an Ansible role with tox across versions**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-tox-multiversion/)

A published role runs for users who do not all have the same ansible-core
version. tox lets you test it against several versions with one command.

tox reads a `tox.ini` file. Each `[testenv:<name>]` section describes an
**environment**: tox creates an isolated Python environment in
`.tox/<name>/`, installs the packages listed in `deps`, then runs the
`commands`. One environment per ansible-core version gives the matrix:

```text
tox.ini
   ├─ [testenv:ansible2.19]  deps: ansible-core==2.19.15  → molecule test
   ├─ [testenv:ansible2.20]  deps: ansible-core==2.20.12  → molecule test
   └─ [testenv:ansible2.21]  deps: ansible-core==2.21.7   → molecule test
```

If one environment fails and the others pass, the role behaves differently
depending on the version.

## 🎯 Objectives

By the end of this course, you will know how to:

1. Write a `tox.ini` with one environment per ansible-core version.
2. Run one environment with `tox -e`, or the whole list with `tox`.
3. Explain why each environment pins its exact version.
4. Name an environment without falling into the dash trap.
5. Add a lint environment, separate from the tests.
6. Tell when `tox -p` saves time, and when it breaks.

## 🔧 Setup

```bash
tox --version
```

The exercises use a small playbook, faster to test than a role with
Molecule. Everything happens in an `essai/` folder, from the lab folder:

```bash
cd labs/tests/tox-multiversion
mkdir essai
cd essai
```

Create `version.yml`, a playbook that prints the ansible-core version
running it:

```yaml
---
- name: Show the Ansible version
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Version in use
      ansible.builtin.debug:
        msg: "ansible-core {{ ansible_version.full }}"
```

## 📚 Exercise 1: a first environment

Create `tox.ini` in `essai/`:

```ini
[tox]
envlist = ansible2.{20,21}
skipsdist = true

[testenv]
commands =
    ansible-playbook version.yml

[testenv:ansible2.20]
deps =
    ansible-core==2.20.12

[testenv:ansible2.21]
deps =
    ansible-core==2.21.7
```

- `envlist` is the list of environments `tox` runs by default.
  `ansible2.{20,21}` expands to `ansible2.20` and `ansible2.21`.
- `skipsdist = true` tells tox the folder is not a Python package to build.
- `[testenv]` holds what all environments share, here the command.
- Each `[testenv:ansible2.X]` holds what changes: the ansible-core version.

List the environments, then run the most recent one:

```bash
tox -l
tox -e ansible2.21
```

```text
ansible2.21: install_deps> python -I -m pip install ansible-core==2.21.7
ansible2.21: commands[0]> ansible-playbook version.yml
...
ok: [localhost] => {
    "msg": "ansible-core 2.21.7"
}
...
  ansible2.21: OK (2.47=setup[2.14]+cmd[0.34] seconds)
  congratulations :) (2.49 seconds)
```

The two `[WARNING]` lines about the inventory are expected: the playbook
targets `localhost` without an inventory.

tox created the environment in `.tox/ansible2.21/`. Query it directly:

```bash
.tox/ansible2.21/bin/ansible --version
```

The first line shows `ansible [core 2.21.7]`. The `ansible` on your machine
has not changed.

## 📚 Exercise 2: the whole matrix

**Your turn:** add version 2.19, pinned to `2.19.15`. You need to change
`envlist` and add a section. Check with `tox -l` that the three environments
show up, then run them all:

```bash
tox
```

Each environment prints its own version, then tox sums up:

```text
    "msg": "ansible-core 2.19.15"
    "msg": "ansible-core 2.20.12"
    "msg": "ansible-core 2.21.7"
  ansible2.19: OK (2.49=setup[2.17]+cmd[0.32] seconds)
  ansible2.20: OK (2.43=setup[2.09]+cmd[0.34] seconds)
  ansible2.21: OK (0.38=setup[0.01]+cmd[0.37] seconds)
  congratulations :) (5.31 seconds)
```

`ansible2.21` starts almost at once (`setup[0.01]`): its environment already
exists from exercise 1, and tox reuses it.

## 📚 Exercise 3: why pin the exact version

In the `[testenv:ansible2.19]` section, replace `ansible-core==2.19.15` with
`ansible-core>=2.19`, then:

```bash
tox -e ansible2.19
```

```text
ansible2.19: recreate env because requirements removed: ansible-core==2.19.15
ansible2.19: install_deps> python -I -m pip install 'ansible-core>=2.19'
...
    "msg": "ansible-core 2.22.1"
...
  ansible2.19: OK (2.52=setup[2.19]+cmd[0.33] seconds)
```

The environment is still called `ansible2.19`, but pip installed the latest
published version. With that kind of range in every section, the three
environments would test the same version and the matrix would prove
nothing. The result would also depend on the day you run tox.

Put `ansible-core==2.19.15` back. tox sees the change and recreates the
environment. `tox -r -e ansible2.19` also forces that recreation, for
example after a Python upgrade.

## 📚 Exercise 4: the dash trap

Rename the `[testenv:ansible2.19]` section to `[testenv:ansible-2.19]`,
then:

```bash
tox -e ansible-2.19
```

```text
ansible-2.19: failed with could not find python interpreter matching any of the specs 2.19
  ansible-2.19: FAIL code 1 (0.02 seconds)
  evaluation failed :( (0.04 seconds)
```

tox splits an environment name on dashes. It reads `2.19` as a requested
Python version, and refuses to start. Write the version stuck to the name:
`ansible2.19`. Put the original name back.

## 📚 Exercise 5: a lint environment

Lint needs no instance: it should fail within seconds, before the long
Molecule cycle.

**Your turn:** add a `[testenv:lint]` section:

- `deps`: `ansible-core==2.21.7`, `ansible-lint==26.11.1` and
  `yamllint==1.38.0`;
- `commands`: `yamllint version.yml`, then `ansible-lint version.yml`, one
  command per line.

`lint` is not in `envlist`: plain `tox` does not run it, you run it with
`tox -e lint`.

To see lint fail, replace `ansible.builtin.debug:` with `debug:` in
`version.yml`, then:

```bash
tox -e lint
```

```text
fqcn[action-core]: Use FQCN for builtin module actions (debug).
version.yml:7:7 Use `ansible.builtin.debug` or `ansible.legacy.debug` instead.

lint: exit 2 (2.08 seconds) ...> ansible-lint version.yml pid=99238
  lint: FAIL code 2 (5.52=setup[3.38]+cmd[0.05,2.08] seconds)
  evaluation failed :( (5.53 seconds)
```

Put `ansible.builtin.debug:` back. Lint passes again:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'.
  lint: OK (2.07=setup[0.02]+cmd[0.05,1.99] seconds)
```

## 📚 Exercise 6: in parallel, or not

`tox -p auto` runs the environments at the same time, one per processor:

```bash
tox -p auto
```

On this playbook, the three environments pass, but each takes less than a
second: there is nothing to gain.

With Molecule, it is different. The three environments run the same
scenario, which creates the same `instance-alma10` container and stores its
state in the same place. In parallel, they step on each other. All three
fail with errors such as:

```text
[ERROR]: Task failed: Command execution failed: Container 'instance-alma10' not found
  ansible2.19: FAIL code 2 (12.11=setup[4.07]+cmd[8.04] seconds)
  ansible2.20: FAIL code 2 (12.22=setup[4.24]+cmd[7.98] seconds)
  ansible2.21: FAIL code 2 (12.30=setup[4.08]+cmd[8.22] seconds)
```

For a Molecule matrix, run `tox` without `-p`: the versions run one after
the other, about a minute each. To go faster, CI can run each `tox -e` on a
separate machine.

## 🔁 With Molecule: what the environment must contain

In the challenge, the command becomes `molecule test`. Each environment must
then install everything the scenario uses, on top of ansible-core:
`molecule`, and `pytest-testinfra` since the scenario checks the role with
testinfra. Without `pytest-testinfra`, everything passes up to verify, which
fails:

```text
ERROR: usage: pytest [options] [file_or_dir] [file_or_dir] [...]
pytest: error: unrecognized arguments: --ansible-inventory --connection
CRITICAL Verifier tests failed
```

pytest is there, but without the testinfra plugin it does not know the
options Molecule passes to it.

## 🧹 Cleanup

```bash
cd ..
rm -r essai
```

The environments in `essai/.tox/` go with the folder.

## 🔍 Things to note

- A tox environment is a `.tox/<name>/` folder reused from one run to the
  next. tox recreates it when its `deps` change.
- The exact version in each section says what a green result is about. A
  range installs the latest published version.
- No dash between `ansible` and the version in an environment name.
- A separate `lint` environment fails fast, without starting an instance.
- `tox -p` only suits environments that share nothing.

## 🤔 Questions

1. Your three environments are green. A 2.22 comes out. What do you change
   in `tox.ini` to test it, and what do you keep?
2. `ansible2.20` fails and the other two pass. Which command reruns only
   that case while you fix the role?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- `tox -e ansible2.21 -- --destroy=never`: what follows `--` is passed to
  the commands only if they contain `{posargs}`, for example
  `molecule test {posargs}`.
- `tox-uv` replaces pip with uv to create environments faster.
