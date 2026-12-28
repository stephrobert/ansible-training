# Molecule: anatomy of a test scenario

> 💡 **Coming straight to this lab without doing the previous ones?**
> This lab runs on your workstation, without the repository VMs. It needs
> Podman, Molecule and the `containers.podman` collection. Molecule comes
> from `mise install`, the collection from
> `ansible-galaxy collection install -r requirements.yml --no-deps`, both run at the
> repository root as the [root README](../../../README.md#installation)
> explains. Install Podman with your distribution's package manager.

## 🧠 Reminder

🔗 [**Testing an Ansible role with Molecule**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tdd-molecule-introduction/)

**Molecule** tests an Ansible role in a throwaway instance, here a Podman
container. A **scenario** describes that test. It lives in
`molecule/default/` next to the role, and each step of the cycle maps to a
playbook:

| Step | Playbook | What it does |
| --- | --- | --- |
| `create` | `create.yml` | creates the instance |
| `prepare` | `prepare.yml` | adds what the image lacks, before the role |
| `converge` | `converge.yml` | applies the role |
| `idempotence` | `converge.yml` | replays the role and fails if a task still changes |
| `verify` | `verify.yml` | checks the state of the instance |
| `destroy` | `destroy.yml` | removes the instance |

`molecule.yml` ties it together. It declares four things:

- the **driver**, which brings the instance to life. Since Molecule 6, the
  only bundled driver is called `default`: it knows neither Podman nor
  Docker, it runs `create.yml` and `destroy.yml`. Those are what call Podman;
- the **platforms**, the list of instances to create, with their image;
- the **provisioner**, always `ansible`, which runs the playbooks;
- the **verifier**, which judges the result: `ansible` for `verify.yml`.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Set up a Molecule bench for a role, starting from an existing scenario.
2. Run the steps one at a time and follow the state of the instance.
3. Write a `verify.yml` that proves the state of a package and a file.
4. Read a verification failure and an idempotence failure.
5. Run the full cycle with `molecule test`.

## 🔧 Setup

Check the three tools:

```bash
cd $ANSIBLE_TRAINING
molecule --version
podman --version
ansible-galaxy collection list containers.podman
```

`molecule --version` must show `molecule 26.12.0` and the `default` driver.
The collection must appear in a 1.x version.

All the exercise files go in `labs/molecule/introduction/essai/`. Git
ignores that folder, and the Cleanup section removes it.

## 📚 Exercise 1: a test bench for a role

The scenario shipped in `molecule/default/` serves the challenge's
`webserver` role. You will reuse its bench for another role, `motd`, which
installs the `tree` tool and writes a welcome message to `/etc/motd`.

Open `molecule/default/molecule.yml` and find the driver, the platform, the
provisioner and the verifier. Note three things:

- the image is an `-init` variant, which starts systemd. A base image has
  no `/sbin/init`;
- the image is pinned by its `sha256` digest: the tag alone may point to
  another image tomorrow;
- `roles_path` points to the project's `roles/` folder. That is where
  Molecule looks for the role named in `converge.yml`.

Then open `create.yml`: it pulls the image and starts the container with
the `containers.podman.podman_container` module.

**Your turn.** Build the bench:

1. The folders `essai/roles/motd/tasks` and `essai/molecule/default`.
2. Copy `molecule.yml`, `create.yml` and `destroy.yml` from the shipped
   scenario into `essai/molecule/default/`.
3. Write `essai/roles/motd/tasks/main.yml` with two tasks: install `tree`
   with `ansible.builtin.dnf`, then write `/etc/motd` with
   `ansible.builtin.copy`, content `Welcome to {{ inventory_hostname }}`,
   mode `0644`.
4. Write `essai/molecule/default/converge.yml`: a play on `hosts: all`, with
   `become: true`, that applies the `motd` role.

`become: true` runs the tasks as root. In this container Molecule already
connects as root, but a role that installs packages must ask for it: on a
real machine, the login account is not root.

Move into `essai/` and look at the scenario state:

```bash
cd essai
molecule list
```

The table has one row per instance. The `instance-alma10` row shows the
`default` driver, and `false` in the `Created` and `Converged` columns.

Create the instance, then run `molecule list` and `podman ps` again:

```bash
molecule create
molecule list
podman ps
```

`Created` turns to `true`, and Podman shows an `instance-alma10` container.
Apply the role:

```bash
molecule converge
```

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`molecule converge` skips the creation, since the instance exists
(`Skipping, instances already created.`). In `molecule list`, `Converged`
is now `true`.

## 📚 Exercise 2: prove the state with verify.yml

A successful `converge` means no task failed. It does not say the machine is
in the intended state. That is the job of `verify.yml`.

**Your turn.** Write `molecule/default/verify.yml`: a play on `hosts: all`,
without `gather_facts`, with three proofs.

1. The package: gather packages with `ansible.builtin.package_facts`, then
   check with `ansible.builtin.assert` that
   `'tree' in ansible_facts.packages`.
2. The file: inspect `/etc/motd` with `ansible.builtin.stat` and
   `register: motd_file`, then check `motd_file.stat.exists`.
3. The content: read `/etc/motd` with `ansible.builtin.slurp` and
   `register: motd`. `slurp` returns the content base64-encoded: check
   `'Welcome to instance-alma10' in (motd.content | b64decode)`.

Give each `assert` a `fail_msg` that says what is missing. Run:

```bash
molecule verify
```

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=6    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**Cause a failure.** In the role, replace `Welcome to` with `Hello from`,
then run `molecule converge` and `molecule verify` again:

```text
fatal: [instance-alma10]: FAILED! => {
    "assertion": "'Welcome to instance-alma10' in (motd.content | b64decode)",
    "changed": false,
    "evaluated_to": false,
    "msg": "/etc/motd does not greet instance-alma10"
}
...
ERROR    [default > verify] Executed: Failed
```

The package and file proofs pass: only the content is wrong, and your
`fail_msg` names it. Put `Welcome to` back, then run `molecule converge`
again.

## 📚 Exercise 3: idempotence

A role is idempotent when a second run changes nothing. Molecule checks it:
the `idempotence` step replays `converge.yml` and fails if a task reports
`changed`.

```bash
molecule idempotence
```

The recap shows `changed=0`, and the step succeeds.

**Your turn.** Add at the end of the role an `ansible.builtin.command: date`
task named `Record the run date`. Run `molecule converge`, then
`molecule idempotence`:

```text
CRITICAL Idempotence test failed because of the following tasks:
*  => motd : Record the run date
ERROR    [default > idempotence] Executed: Failed
```

The `command` module cannot tell whether its command modified anything: it
reports `changed` every time. Here, `date` modifies nothing. Add
`changed_when: false` under the task, and run `molecule idempotence` again:
it succeeds.

## 📚 Exercise 4: the full cycle

The commands of the exercises keep the instance between runs: that is what
you want while writing a role. `molecule test` starts from a fresh instance
and runs the whole sequence:

```bash
molecule test
```

At the end, Molecule sums up each step:

```text
default > destroy: Executed: Successful
default > syntax: Executed: Successful
default > create: Executed: Successful
default > converge: Executed: Successful
default > idempotence: Executed: Successful
default > verify: Executed: Successful
default > destroy: Executed: Successful
```

The summary also lists `Missing playbook` steps (`prepare`, `side_effect`,
`cleanup`) and a `dependency` step without a requirements file. This bench
does not have them, and they are not errors.

`molecule test` destroys the instance at the end, even on success.
`molecule list` shows `Created false` again, and `podman ps -a` no longer
shows `instance-alma10`.

## 🧹 Cleanup

`molecule test` already destroyed the instance. Remove the exercise folder:

```bash
cd $ANSIBLE_TRAINING/labs/molecule/introduction
rm -r essai
```

## 🔍 Things to note

- The `default` driver creates nothing on its own. Without `create.yml`,
  Molecule skips the step with `Missing playbook`, then `converge` fails on
  `Could not resolve hostname instance-alma10`: the instance does not exist.
- `converge`, `verify` and `idempotence` reuse the existing instance.
  `molecule test` starts from scratch and destroys everything at the end.
- A successful `converge` does not prove the state: `verify.yml` does.
- A `command` or `shell` task that modifies nothing is declared with
  `changed_when: false`, otherwise idempotence fails.

## 🤔 Reflection questions

1. A colleague writes a `verify.yml` whose only task is
   `ansible.builtin.assert` with `that: [true]`. `molecule test` passes. What
   does it prove?

   <details><summary>Answer</summary>

   Nothing: the condition is always true. An assertion must be about a state
   gathered from the instance, such as a package, a file or a content.

   </details>

2. You are tuning one task of the role and you fix it ten times in a row.
   Should you run `molecule test` each time?

   <details><summary>Answer</summary>

   No: `molecule converge` then `molecule verify` keep the instance and are
   much faster. `molecule test` is for the end, to confirm that everything
   passes on a fresh instance.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).
