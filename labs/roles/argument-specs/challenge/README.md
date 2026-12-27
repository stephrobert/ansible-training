# A typo that only blew up ten minutes in

## The situation

Yesterday a colleague called your `webserver` role with `webserver_state:
enabled`. There is no such choice. Ansible said nothing, ran happily for ten
minutes, then died deep inside a package task with a stack trace nobody could
read. The value was wrong from the first second, but the role had no way to say
so. A role that trusts its inputs makes its users pay for its silence.

Your mission, from your workstation:

1. Deploy the `webserver` role on **db1.lab** with **valid** inputs: listening
   port **8090**, plus a package state and a service state chosen from the
   allowed values, and a custom index page.
2. Rely on the role's `meta/argument_specs.yml`, which **types, constrains and
   documents** its input variables, so a wrong value is rejected **before the
   first task runs**, not ten minutes later.
3. Feed it a deliberately invalid value and read the rejection message: it must
   name the variable and list what was allowed.
4. Check that a run with valid values still passes the validation step cleanly.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/argument-specs/ (in French)

## 🎯 Challenge — Argument specs with valid + invalid values

### ✅ Objective

Write `challenge/solution.yml` that on **db1.lab** uses the `webserver`
role with **valid values** to demonstrate that:

1. The role runs without error on valid values.
2. The pytest test can **run the same solution with an invalid value
   passed via `--extra-vars`** and observe that `argument_specs` rejects it.

### 🧩 Stuck?

```bash
dsoxlab hint roles-argument-specs
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧩 Skeleton

```yaml
---
# Challenge: demonstrate that argument_specs automatically validates the inputs.
- name: Challenge - webserver avec argument_specs
  hosts: ???
  become: ???

  roles:
    - role: webserver
      vars:
        webserver_listen_port: ???       # The test expects 8090
        webserver_state: ???             # ← VALID choice among present/absent/latest
        webserver_service_state: ???     # ← VALID choice among started/stopped/restarted/reloaded
        webserver_index_content: "Lab 61 argument_specs validés sur {{ inventory_hostname }}"
```

> 💡 **Pitfalls**:
>
> - **Runtime validation**: `argument_specs.yml` generates an automatic
>   task `Validating arguments against arg spec 'main'` at the very
>   start of the role. If a value is invalid, the play **crashes before
>   executing a single task**.
> - **`type: int`**: a quoted `webserver_listen_port: "8090"` passes the
>   validation, but the variable stays a string inside the role. Write
>   numbers without quotes.
> - **`choices:` case-insensitive**: no, it is case-sensitive. `Started`
>   ≠ `started`: strict respect of the value declared in `choices:`.

### 🚀 Run

#### Normal run (valid values)

```bash
ansible-playbook labs/roles/argument-specs/challenge/solution.yml
```

Run it from the root of the repository.

🔍 The role runs normally, you see the
`Validating arguments against arg spec 'main'` task pass `ok`.

#### Run with an INVALID value (by hand, to observe the message)

```bash
ansible-playbook labs/roles/argument-specs/challenge/solution.yml \
    --extra-vars "webserver_state=valeur_invalide"
```

🔍 Expected output:

```text
fatal: [db1.lab]: FAILED!
"argument_errors": [
  "value of webserver_state must be one of: present, absent, latest, got: valeur_invalide"
]
```

This is exactly what the pytest test reproduces to validate that argument_specs
is indeed active.

### 🧪 Automated validation

```bash
dsoxlab check roles-argument-specs
```

The test checks:

- `nginx` installed on db1.
- `nginx` runs and really listens on port 8090.
- The welcome page contains `argument_specs validés`.
- `meta/argument_specs.yml` exists and contains `argument_specs:` + `main:`.
- **The test re-runs the playbook with `webserver_state=valeur_invalide`** and
  checks that argument_specs rejects it: non-zero exit code and a message that
  names the offending value.
- A second run of your playbook changes nothing.

### 🧹 Reset

```bash
dsoxlab clean roles-argument-specs
```

### 💡 Going further

- **Document a `path:` option**: for file paths.
  `argument_specs` does not check existence: combine with `assert:`
  in the 1st task.
- **`type: dict` with nested `options:`**: validates the internal structure
  of a dict. Very powerful for complex configs.
- **Lint**:

  ```bash
  ansible-lint labs/roles/argument-specs/roles/webserver
  ```

  The repository's `production` profile passes even without
  `argument_specs.yml`: it does not require it.
