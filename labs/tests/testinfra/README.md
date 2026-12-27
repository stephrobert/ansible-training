# Molecule + testinfra: Python assertions on a role

> 💡 **Coming straight to this lab without doing the previous ones?**
> This lab runs on your workstation, without the repository VMs. It needs
> Podman, Molecule and the `containers.podman` collection, installed as in
> the [molecule/introduction](../../molecule/introduction/) lab. Check:
>
> ```bash
> cd $ANSIBLE_TRAINING
> molecule --version
> podman --version
> ```
>
> Molecule and Podman must answer. Otherwise, run `mise install` at the
> repository root and go back to the [root README](../../../README.md#installation).

## 🧠 Reminder

🔗 [**Molecule tests with testinfra**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-testinfra/)

After `molecule converge`, Molecule runs a **verifier** to check the
instance. By default, it is the `verify.yml` playbook, written in YAML. The
**testinfra** verifier replaces it with Python tests, stored in
`molecule/default/tests/`.

A testinfra test is a function whose name starts with `test_`. It receives
a `host` argument, which stands for the machine under test, and checks its
state with `assert`:

```python
def test_sshd_installed(host):
    assert host.package("openssh-server").is_installed
```

You write nothing to create `host`: the `pytest-testinfra` package provides
it. pytest calls this kind of argument a **fixture**. Molecule runs pytest
against the scenario instance, and every check goes into the container.

A scenario has a single verifier: with testinfra, `verify.yml` is no longer
played.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Install** pytest and testinfra so that Molecule finds them.
2. **Declare** testinfra as the verifier of a scenario.
3. **Write** tests with `host.package`, `host.service`, `host.socket` and
   `host.run`, then read a failure.
4. **Replay** one test over several values with `@pytest.mark.parametrize`.
5. **Spot** a test that ran on your workstation instead of the instance.

## 🔧 Setup

Molecule runs the `pytest` command it finds in your `PATH`. You therefore
need a `pytest` command that holds the testinfra plugin. First check whether
you have one:

```bash
pytest --version
```

If the command is not found, install pytest with testinfra in its
environment:

```bash
uv tool install pytest==9.2.0 --with pytest-testinfra==11.0.0
```

With pipx, the two equivalent commands are `pipx install pytest==9.2.0`
then `pipx inject pytest pytest-testinfra==11.0.0`.

If you already had a `pytest`, check that it sees testinfra. Run
`uv tool list --show-with` or `pipx list --include-injected`: `pytest-testinfra` must show up
with `pytest`.

All exercise files go into `labs/tests/testinfra/essai/`. Git ignores this
folder, and the Cleanup section removes it.

## 📚 Exercise 1: a test bench with testinfra

The course tests a small `cache` role, which installs Redis. The challenge
deals with the lab's `webserver` role.

Move to the lab folder, create the tree and copy the lab's test bench, that
is the playbooks that create and destroy the instance:

```bash
cd $ANSIBLE_TRAINING/labs/tests/testinfra
mkdir -p essai/roles/cache/tasks essai/molecule/default/tests
cp molecule/default/create.yml molecule/default/destroy.yml essai/molecule/default/
cp molecule/default/molecule.yml molecule/default/requirements.yml essai/molecule/default/
```

**Your turn**: write `essai/roles/cache/tasks/main.yml` with two tasks.

1. `ansible.builtin.dnf` installs the `redis` package;
2. `ansible.builtin.systemd_service` starts the `redis` service and enables
   it at boot.

Then `essai/molecule/default/converge.yml`: a play on `hosts: all`, with
`become: true`, that applies the `cache` role.

Finally open `essai/molecule/default/molecule.yml`. At the end, the
`verifier:` block holds a `???`. Replace it with testinfra, with the option
that prints each test on its own line:

```yaml
verifier:
  name: testinfra
  options:
    v: true
```

Create the instance and apply the role:

```bash
cd essai
molecule converge
```

<details><summary>What you should read</summary>

```text
TASK [cache : Installer redis] *************************************************
changed: [instance]

TASK [cache : Démarrer redis et l'activer au boot] *****************************
changed: [instance]

PLAY RECAP *********************************************************************
instance                   : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The task names are yours. The first run downloads the image: count one more
minute.

</details>

## 📚 Exercise 2: a first test, and a failure to read

Create `essai/molecule/default/tests/test_cache.py` with this first test:

```python
"""testinfra tests for the cache role."""


def test_redis_installed(host):
    assert host.package("redis").is_installed
```

**Your turn**: add a `test_redis_running_and_enabled(host)` function. It
gets the service with `host.service("redis")` and checks two attributes:
`is_running` and `is_enabled`.

Run the tests, still from `essai/`:

```bash
molecule verify
```

<details><summary>What you should read</summary>

```text
plugins: testinfra-11.0.0
collecting ... collected 2 items

tests/test_cache.py::test_redis_installed[ansible://instance] PASSED     [ 50%]
tests/test_cache.py::test_redis_running_and_enabled[ansible://instance] PASSED [100%]

============================== 2 passed in 14.12s ==============================
```

`[ansible://instance]` tells where the test ran: on the `instance`
instance, reached through Ansible.

</details>

Now make a test fail to learn how to read the report. In
`test_redis_installed`, replace `"redis"` with `"redis-server"`, the package
name on Debian. Run `molecule verify` again.

<details><summary>What you should read</summary>

```text
tests/test_cache.py::test_redis_installed[ansible://instance] FAILED     [ 50%]
[...]
E       AssertionError: assert False
E        +  where False = <package redis-server>.is_installed
[...]
FAILED tests/test_cache.py::test_redis_installed[ansible://instance] - Asserti...
========================= 1 failed, 1 passed in 15.20s =========================
CRITICAL Verifier tests failed
```

The `FAILED` line names the test. The `E` lines give the cause: the
`redis-server` package is not installed. The command returns code 1.

</details>

Put `"redis"` back before going on.

## 📚 Exercise 3: a listening port, and what the instance needs

Redis listens on port 6379 of address `127.0.0.1`.

**Your turn**: add a `test_redis_listens_on_6379(host)` test that checks
`host.socket("tcp://127.0.0.1:6379").is_listening`. Run `molecule verify`.

The test fails, but not because Redis does not listen:

```text
E           RuntimeError: could not use the Socket module, either "ss" or "netstat" utility is required in $PATH
```

`host.socket` runs the `ss` command **inside the instance** to list the
ports. The lab image has neither `ss` nor `netstat`. This is a gap in the
test environment, not in the role: it is fixed in `prepare.yml`, the
playbook Molecule plays before the role.

**Your turn**: write `essai/molecule/default/prepare.yml`. A play on
`hosts: all`, without fact gathering (`gather_facts: false`), with one
`ansible.builtin.dnf` task that installs the `iproute` package, the one that
provides `ss`. Then:

```bash
molecule converge
molecule verify
```

The `converge` plays your `prepare.yml` before the role: the instance had
never been prepared yet. All three tests pass.

## 📚 Exercise 4: run a command, and one test for several values

`host.run` runs a command inside the instance and returns its return code
(`rc`) and its output (`stdout`). The `redis-cli ping` command answers
`PONG` when Redis works.

**Your turn**: add `test_redis_answers(host)`. It runs `redis-cli ping` and
checks that `rc` is 0 and that the output, without the final newline, is
`PONG`.

<details><summary>Answer</summary>

```python
def test_redis_answers(host):
    answer = host.run("redis-cli ping")
    assert answer.rc == 0
    assert answer.stdout.strip() == "PONG"
```

</details>

Checking three packages does not take three functions. The
`@pytest.mark.parametrize` decorator replays a test with each value of a
list. Create `essai/molecule/default/tests/test_packages.py`:

```python
"""One test, several packages."""
import pytest


@pytest.mark.parametrize("package", ["redis", "iproute", "nmap"])
def test_package_installed(host, package):
    assert host.package(package).is_installed
```

**Before running it**, say which case will fail. Then run
`molecule verify`.

<details><summary>What you should read</summary>

```text
tests/test_packages.py::test_package_installed[ansible://instance-redis] PASSED [ 71%]
tests/test_packages.py::test_package_installed[ansible://instance-iproute] PASSED [ 85%]
tests/test_packages.py::test_package_installed[ansible://instance-nmap] FAILED [100%]
[...]
========================= 1 failed, 6 passed in 25.39s =========================
```

Each value becomes a separate test, with its name in brackets. The failure
points straight at `nmap`, which nobody installed.

</details>

Remove `"nmap"` from the list and run again: the six tests pass.

## 📚 Exercise 5: a test run in the wrong place

Run pytest yourself, without Molecule, still from `essai/`:

```bash
pytest -v molecule/default/tests/test_cache.py
```

Read the brackets: `[local]` replaces `[ansible://instance]`. With no
machine designated, testinfra tests **your workstation**. Here the tests
fail, because Redis is not installed there. On a workstation where Redis
runs, they would pass without ever touching the instance.

Keep the reflex: before trusting a green result, read in the brackets which
machine was tested.

## 🧹 Cleanup

Destroy the instance, then remove the trial folder:

```bash
molecule destroy
cd $ANSIBLE_TRAINING/labs/tests/testinfra
rm -r essai
```

`podman ps -a` must no longer list an `instance` container.

## 🔍 Things to note

- Molecule calls the `pytest` command from the `PATH`. It must hold the
  testinfra plugin, otherwise `molecule verify` fails on
  `No such file or directory: 'pytest'` or on `fixture 'host' not found`.
- `verifier: name: testinfra` replaces `verify.yml`: a scenario has a single
  verifier.
- `host.socket` needs `ss` or `netstat` inside the instance. What the image
  lacks goes into `prepare.yml`, not into the role.
- `parametrize` makes one test per value, and the failure names the value.
- `[local]` in a test name means your workstation was tested.

## 🤔 Reflection questions

1. Your role installs nginx and makes it listen on 8080. A colleague writes
   this test, which passes. What does it really prove?

   ```python
   def test_conf_present(host):
       assert host.file("/etc/nginx/nginx.conf").exists
   ```

   <details><summary>Answer</summary>

   That the file exists. Not that it is valid, nor that nginx runs, nor that
   it listens on 8080. `host.run("nginx -t").rc == 0`,
   `host.service("nginx").is_running` and a socket test prove the effect,
   not the presence of a file.

   </details>

2. Your team only writes YAML. Should its scenarios move to testinfra?

   <details><summary>Answer</summary>

   Not for simple checks: `verify.yml` keeps the tests in the role's
   language, with no Python to maintain. testinfra pays off when checks
   carry conditions or repeat over many values.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).
