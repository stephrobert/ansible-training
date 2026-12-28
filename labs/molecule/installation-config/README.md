# Molecule: enriching a scenario beyond the minimum

> 💡 **Coming straight to this lab without doing the previous ones?**
> This lab runs on your workstation, without the repository VMs. It needs
> Podman, Molecule and the `containers.podman` collection, installed as in
> the [molecule/introduction](../introduction/) lab. Check:
>
> ```bash
> cd $ANSIBLE_TRAINING
> molecule --version
> podman --version
> ```

## 🧠 Reminder

🔗 [**Molecule: advanced configuration**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-installation-config/)

A minimal scenario fits in three files: `molecule.yml`, `converge.yml` and
`verify.yml`. As soon as the role assumes something the image lacks, or you
want to test it with other values than its defaults, you enrich the
scenario:

| Item | Where | What it is for |
| --- | --- | --- |
| `prepare.yml` | `molecule/default/` | put in the instance what the role assumes is already there |
| `requirements.yml` | `molecule/default/` | declare the collections and roles the scenario depends on |
| `host_vars` | `molecule.yml`, under `provisioner.inventory` | give variables to an instance, without touching the role |
| `test_sequence` | `molecule.yml`, under `scenario` | choose the steps of `molecule test` |
| `callbacks_enabled` | `molecule.yml`, under `provisioner.config_options.defaults` | enable Ansible callbacks, such as the time spent per task |

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Write a `prepare.yml` and know when Molecule replays it.
2. Declare a `requirements.yml` and wire it to the scenario.
3. Override a role variable through `host_vars`, on the right instance.
4. Write a `test_sequence` suited to the scenario.
5. Measure the time of each task with `profile_tasks`.

## 🔧 Setup

All the exercise files go in `labs/molecule/installation-config/essai/`.
Git ignores that folder, and the Cleanup section removes it.

The test role is called `banniere`. It writes a text to `/etc/issue.net` and
adds `Banner /etc/issue.net` to the sshd configuration, so that this text is
shown before every SSH login.

**Your turn.** Set up the bench:

1. The folders `essai/roles/banniere/tasks`, `essai/roles/banniere/defaults`
   and `essai/molecule/default`.
2. Copy `create.yml` and `destroy.yml` from this lab's scenario into
   `essai/molecule/default/`. Also copy the `molecule.yml` of the
   molecule/introduction lab: this lab's one is to be completed, that is the
   challenge.
3. The role's `defaults/main.yml`: `banniere_texte: "Restricted access"`.
4. The role's `tasks/main.yml`, two tasks:
   - `ansible.builtin.copy` writes `"{{ banniere_texte }}\n"` to
     `/etc/issue.net`, mode `0644`;
   - `ansible.builtin.lineinfile` puts the line `Banner /etc/issue.net` in
     `/etc/ssh/sshd_config`, with `regexp: '^#?Banner '` and
     `validate: /usr/sbin/sshd -t -f %s`. `validate` has sshd check the file
     before it is put in place.
5. `converge.yml`: a play on `hosts: all`, with `become: true`, that applies
   the `banniere` role.
6. `verify.yml`: read `/etc/issue.net` with `ansible.builtin.slurp`, then
   check with `ansible.builtin.assert` that the decoded text contains
   `Test machine`. That is the value exercise 3 will give the variable.

## 📚 Exercise 1: prepare.yml

Move into `essai/` and apply the role:

```bash
cd essai
molecule converge
```

```text
fatal: [instance-alma10]: FAILED! => {"changed": false, "msg": "Destination /etc/ssh/sshd_config does not exist !", "rc": 257}
```

The image has no SSH server. The role is right not to install it: it
configures the banner, and on a real machine sshd is already there. What the
image lacks goes in `prepare.yml`, which runs between `create` and
`converge`.

**Your turn.** Write `molecule/default/prepare.yml`: a play on `hosts: all`,
with `become: true` and `gather_facts: false`, that installs
`openssh-server` with `ansible.builtin.dnf`, then starts the `sshd` service
with `ansible.builtin.systemd_service`. On its first start, sshd generates
its host keys. Without them, `sshd -t` refuses to validate the
configuration:

```text
failed to validate: rc:1 error:sshd: no hostkeys available -- exiting.
```

Run `molecule converge` again. Molecule first runs `prepare.yml`, then the
role passes:

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Molecule records that an instance was prepared. On the next `converge`, it
shows `WARNING  [default > prepare] Skipping, instances already prepared.`

**Change the prepare.** Add `iproute` to the package list, then run
`molecule prepare`. Molecule again answers
`Skipping, instances already prepared.` and installs nothing. To replay
`prepare.yml` on an instance that is already prepared:

```bash
molecule prepare --force
```

`podman exec instance-alma10 rpm -q iproute` then shows the package. A fresh
instance, after `molecule destroy`, also replays the prepare.

## 📚 Exercise 2: requirements.yml

The bench depends on the `containers.podman` collection: it is what creates
the container in `create.yml`. A fresh workstation without it cannot run
the scenario.

Without `type`, a `requirements.yml` entry is downloaded from the public
Galaxy server. This lab does not use it: Galaxy suffered a security incident in
December 2026, and nothing guarantees the content it serves. The collection
therefore comes from its Git repository, pinned to a commit: a tag can be
moved, a commit always points to the same content.

`git ls-remote` gives the commit of a version:

```bash
git ls-remote https://github.com/containers/ansible-podman-collections.git refs/tags/1.19.2
```

```text
044272fc9dac84209c3252faaed4219f6bf51184	refs/tags/1.19.2
```

**Your turn.** Write `molecule/default/requirements.yml` with a
`collections` key that declares `containers.podman` 1.19.2: `name:` the
repository URL (`https://github.com/containers/ansible-podman-collections.git`),
`type: git`, and `version:` the commit above. Run:

```bash
molecule dependency
```

```text
HEAD is now at 044272f Release 1.19.2 version
Starting galaxy collection install process
Process install dependency map
Starting collection install process
containers.podman:1.19.2 was installed successfully
INFO     [default > dependency] Dependency completed successfully.
WARNING  [default > dependency] Missing collections requirements file: collections.yml
```

Molecule cloned the repository at the requested commit and installed the
collection. But it also looks for a `collections.yml`. By default, the
`dependency` step reads two files: `requirements.yml` and `collections.yml`.
To have it read a single file, declare it in `molecule.yml`, with `no-deps`:

```yaml
dependency:
  name: galaxy
  options:
    requirements-file: ${MOLECULE_SCENARIO_DIRECTORY}/requirements.yml
    no-deps: true
```

`no-deps: true` makes Molecule pass `--no-deps` to `ansible-galaxy`. Without
it, the dependencies of a Git collection would be looked up on Galaxy.
`containers.podman` has none, but `ansible.posix`, `ansible.netcommon` and
others declare some: with `--no-deps`, nothing gets installed that is not
written in `requirements.yml`.

Run `molecule dependency` again: the warning is gone, and the step ends in
`Executed: Successful`.

## 📚 Exercise 3: host_vars

Run `molecule verify`:

```text
fatal: [instance-alma10]: FAILED! => {
    "assertion": "'Test machine' in (banniere.content | b64decode)",
    "changed": false,
    "evaluated_to": false,
    "msg": "/etc/issue.net does not hold « Test machine »"
}
```

The role wrote its default value, `Restricted access`. To test another value
without changing the role, give it to the instance in `molecule.yml`:

```yaml
provisioner:
  name: ansible
  inventory:
    host_vars:
      instance:
        banniere_texte: Test machine
```

**Your turn.** Add this `inventory` block under `provisioner`, without
touching the rest of the block. Run `molecule converge`, then
`molecule verify`. The check still fails, with the same message, and
`converge` changed nothing (`changed=0`).

The key under `host_vars` is an instance name. No instance is called
`instance`: the platform in `molecule.yml` is called `instance-alma10`.
Molecule shows no error, the variable is simply given to a machine that does
not exist.

Replace `instance:` with `instance-alma10:`, then run `molecule converge`
(`changed=1`) and `molecule verify` again:

```text
PLAY RECAP *********************************************************************
instance-alma10            : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

## 📚 Exercise 4: test_sequence

Destroy the instance, then run the full cycle:

```bash
molecule destroy
molecule test
```

The first useful line gives the default sequence:

```text
INFO     [default > discovery] scenario test matrix: dependency, cleanup, destroy, syntax, create, prepare, converge, idempotence, side_effect, verify, cleanup, destroy
```

`idempotence` is already part of it. The sequence also holds `side_effect`
and two `cleanup` steps, for which this bench has no playbook. Each ends in
`Executed: Missing playbook (Remove from test_sequence to suppress)`.

**Your turn.** Declare in `molecule.yml` a sequence without the steps the
bench does not use, keeping `prepare`, `converge`, `idempotence` and
`verify`:

```yaml
scenario:
  test_sequence:
    - dependency
    - destroy
    - syntax
    - create
    - prepare
    - converge
    - idempotence
    - verify
    - destroy
```

Run `molecule test` again. The sequence shown is yours, and the recap no
longer counts any missing step:

```text
INFO     [default > discovery] scenario test matrix: dependency, destroy, syntax, create, prepare, converge, idempotence, verify, destroy
...
default                   : actions=9  successful=8  disabled=0  skipped=0  missing=0  failed=0
```

Removing `idempotence` from that list would be enough to let a role pass
that changes something on every run. Keep it.

## 📚 Exercise 5: time spent per task

**Your turn.** In `molecule.yml`, under
`provisioner.config_options.defaults`, add:

```yaml
      callbacks_enabled: ansible.posix.profile_tasks, ansible.posix.timer
      result_format: yaml
```

`profile_tasks` times each task, `timer` times the whole playbook.
`result_format: yaml` shows a task result as YAML instead of a line of
JSON, which reads better when a task fails. Both callbacks come from the
`ansible.posix` collection.

Run `molecule converge`. After each playbook, the tasks are sorted from
slowest to fastest. For `prepare.yml`:

```text
===============================================================================
Install the SSH server the role assumes is there ----------------------- 10.70s
Start sshd, which generates its host keys ------------------------------- 1.63s
PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 12 seconds
```

Your durations will differ. Installing a package almost always dominates:
that is what you try not to replay.

## 🧹 Cleanup

Destroy the instance, then remove the exercise folder:

```bash
molecule destroy
cd $ANSIBLE_TRAINING/labs/molecule/installation-config
rm -r essai
```

`podman ps -a` must no longer list `instance-alma10`.

## 🔍 Things to note

- `prepare.yml` runs once per instance. After a change:
  `molecule prepare --force`, or a fresh instance.
- What the role assumes is there goes in `prepare.yml`. What the role must
  install stays in the role.
- Without `requirements-file`, the `dependency` step reads
  `requirements.yml` and also looks for `collections.yml`.
- `no-deps: true` in `molecule.yml` becomes `--no-deps` for
  `ansible-galaxy`: dependencies are written in `requirements.yml`.
- A `host_vars` key that matches no platform is ignored without a message.
- The default `molecule test` sequence already includes `idempotence`.

## 🤔 Reflection questions

1. Your role installs nginx and opens its port in firewalld. The test image
   has no firewalld. Should its installation go in the role or in
   `prepare.yml`?

   <details><summary>Answer</summary>

   In `prepare.yml`, if firewalld is already present on the target machines:
   the role only manages nginx and its port. If the role must also work on
   machines without firewalld, installing it becomes a task of the role, and
   the test must prove it.

   </details>

2. A colleague removes `idempotence` from the `test_sequence` because
   `molecule test` failed at that step. What did they lose?

   <details><summary>Answer</summary>

   The check that showed a task changes something on every run. The defect
   is still in the role. The task has to be fixed, for example with an
   idempotent module or `changed_when`.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).
