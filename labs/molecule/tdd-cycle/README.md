# Molecule: write the test before the role

> 💡 Prerequisites: Molecule and Podman installed, and the
> [Molecule: first scenario](../introduction/) lab done.

## 🧠 Reminder

🔗 [**TDD cycle with Molecule**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-tdd-cycle/)

TDD (Test-Driven Development) reverses the usual order. You write the test
first, watch it fail, then write the minimum code that makes it pass. With
Molecule, the test is `verify.yml` and the code is the role:

```text
1. verify.yml           → molecule verify fails         (red)
2. tasks/main.yml       → molecule verify passes        (green)
3. clean up the role    → molecule test stays green     (refactor)
```

A test you have never seen fail proves nothing: it may pass whatever the
role does.

## 🎯 Objectives

By the end of this course, you will know how to:

1. Write a role's assertions before its tasks, and watch them fail.
2. Declare in `meta/argument_specs.yml` the variables the role accepts, and
   read the rejection of a malformed call.
3. Write the minimum tasks that make the tests pass.
4. Break the role on purpose to check that a test catches it.
5. Clean up the role while keeping `molecule test` green, idempotence
   included.

## 🔧 Setup

The exercises build a small `dossiers` role, which creates directories with
a given mode. It is separate from the challenge's `users` role. Everything
happens in an `essai/` folder, from the lab folder:

```bash
cd labs/molecule/tdd-cycle
mkdir -p essai/roles/dossiers/tasks essai/roles/dossiers/defaults
mkdir -p essai/roles/dossiers/meta essai/molecule/default
cp molecule/default/molecule.yml essai/molecule/default/
cp molecule/default/create.yml essai/molecule/default/
cp molecule/default/destroy.yml essai/molecule/default/
cp molecule/default/requirements.yml essai/molecule/default/
cd essai
```

The copied scenario starts an `instance-alma10` instance, an AlmaLinux 10
container with systemd.

Create an empty `roles/dossiers/tasks/main.yml`, containing only:

```yaml
---
[]
```

Create `roles/dossiers/defaults/main.yml`:

```yaml
---
dossiers_a_creer: []
dossiers_mode_defaut: "0755"
```

Create `molecule/default/converge.yml`. This is the input data: two
directories, one of them without a mode.

```yaml
---
- name: Converge
  hosts: all
  become: true
  vars:
    dossiers_a_creer:
      - path: /srv/depot
        mode: "0750"
      - path: /srv/journaux
  roles:
    - role: dossiers
```

## 📚 Exercise 1: the test first (red)

You describe what the role must produce, before writing a single task.
Start `molecule/default/verify.yml` like this:

```yaml
---
- name: Verify
  hosts: all
  gather_facts: false
  tasks:
    - name: Read /srv/depot
      ansible.builtin.stat:
        path: /srv/depot
      register: depot

    - name: Assert /srv/depot is a directory
      ansible.builtin.assert:
        that:
          - depot.stat.isdir is defined and depot.stat.isdir
        fail_msg: "/srv/depot is not a directory"
```

**Your turn:** add two assertions.

- `/srv/depot` has mode `0750`. The field to compare is `depot.stat.mode`, a
  string such as `'0750'`.
- `/srv/journaux` exists and has mode `0755`, the default mode. You need a
  second `stat` first.

Each assertion has a `fail_msg` that says what is missing.

Run the role, then the tests:

```bash
molecule converge
molecule verify
```

Converge passes: the role has no task, it does nothing.

```text
instance-alma10            : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Verify fails on the first assertion, with your message:

```text
fatal: [instance-alma10]: FAILED! =>
    assertion: depot.stat.isdir is defined and depot.stat.isdir
    changed: false
    evaluated_to: false
    msg: /srv/depot is not a directory
```

This is the intended starting point. The test describes a result the role
does not produce yet.

## 📚 Exercise 2: declare the accepted variables

The `meta/argument_specs.yml` file declares the role's variables, their type
and which ones are required. Ansible checks them before the role's first
task. You write it now, because it sets the shape of the data the tasks will
read.

Start `roles/dossiers/meta/argument_specs.yml`:

```yaml
---
argument_specs:
  main:
    short_description: Create directories
    options:
      dossiers_a_creer:
        type: list
        elements: dict
        default: []
        description: Directories to create
```

**Your turn:**

- under `dossiers_a_creer`, add an `options:` block that declares two fields
  for each element: `path`, of type `path` and required
  (`required: true`), and `mode`, of type `str`;
- also declare `dossiers_mode_defaut`, of type `str`, defaulting to
  `"0755"`.

Check that the validation works. In `converge.yml`, replace
`path: /srv/journaux` with `chemin: /srv/journaux`, then:

```bash
molecule converge
```

The role stops on the validation task, before creating anything:

```text
TASK [dossiers : Validating arguments against arg spec 'main' - Create directories] ***
[ERROR]: Task failed: Action failed: Validation of arguments failed:
missing required arguments: path found in dossiers_a_creer
dossiers_a_creer.chemin. Supported parameters include: mode, path.
```

The message names the missing field and the unknown one. Put
`path: /srv/journaux` back in `converge.yml`.

## 📚 Exercise 3: the minimum that passes (green)

**Your turn:** write a single task in `roles/dossiers/tasks/main.yml`:

- the `ansible.builtin.file` module with `state: directory`;
- a `loop:` over `dossiers_a_creer`;
- `path` taken from `item.path`;
- `mode` taken from `item.mode`, or from `dossiers_mode_defaut` when the
  element does not give one. The `default()` filter makes that choice.

No hard-coded directory name: the role creates what it is asked for.

```bash
molecule converge
molecule verify
```

The loop handles both elements:

```text
changed: [instance-alma10] => (item={'path': '/srv/depot', 'mode': '0750'})
changed: [instance-alma10] => (item={'path': '/srv/journaux'})
```

Verify passes, each assertion answers `All assertions passed`, and the recap
ends with `failed=0`.

## 📚 Exercise 4: break the role to test the test

A green test does not yet tell you it can see a mistake. Break the role on
purpose. In `tasks/main.yml`, replace the mode line with:

```yaml
    mode: "{{ dossiers_mode_defaut }}"
```

The role now ignores the requested mode.

```bash
molecule converge
molecule verify
```

Converge passes and changes `/srv/depot`:

```text
changed: [instance-alma10] => (item={'path': '/srv/depot', 'mode': '0750'})
ok: [instance-alma10] => (item={'path': '/srv/journaux'})
```

Verify catches it:

```text
fatal: [instance-alma10]: FAILED! =>
    ...
    msg: /srv/depot does not have mode 0750
```

If your verify stayed green here, an assertion on the mode would be missing.

**Your turn:** put back the line from exercise 3, then run
`molecule converge` and `molecule verify` until green.

## 📚 Exercise 5: clean up and stay green

The loop output shows each element's whole dictionary. **Your turn:** add a
`loop_control` with `label: "{{ item.path }}"` to the task, then:

```bash
molecule converge
```

The output now shows only the path. Nothing changes on the instance:

```text
ok: [instance-alma10] => (item=/srv/depot)
ok: [instance-alma10] => (item=/srv/journaux)
```

Now run the full cycle, on a fresh instance:

```bash
molecule test
```

It destroys the instance, creates it again, applies the role, runs it a
second time for idempotence, then runs verify. The idempotence step is not
optional: the second run must end with `changed=0`, otherwise
`molecule test` fails. The cycle ends like this:

```text
INFO     [default > idempotence] Executed: Successful
INFO     [default > verify] Executed: Successful
INFO     [default > destroy] Executed: Successful
```

## 🧹 Cleanup

`molecule test` has already destroyed the instance. If you stopped earlier,
run `molecule destroy`. Then remove the practice folder:

```bash
cd ..
rm -r essai
```

## 🔍 Things to note

- The red of exercise 1 matters as much as the green: it shows the test
  really looks at the instance.
- `argument_specs.yml` rejects a malformed call before the first task, with
  a message that names the field at fault.
- `molecule converge` then `molecule verify` keep the instance between two
  attempts. `molecule test` starts from a fresh instance and adds
  idempotence.
- Breaking the role on purpose is how you find out whether an assertion is
  missing.

## 🤔 Questions

1. In exercise 4, converge finished without error. What showed that the
   role no longer did what was expected?
2. You add a third directory to `converge.yml`, `/srv/sauvegardes` with mode
   `0700`. What do you change first, and what should `molecule verify` show
   right after?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- `molecule test --destroy=never` keeps the instance at the end of the
  cycle, so you can inspect it with `molecule login`.
- `ansible-doc ansible.builtin.validate_argument_spec` describes the module
  Ansible calls to check `argument_specs.yml`.
