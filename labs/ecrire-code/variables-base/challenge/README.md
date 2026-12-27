# The default that got committed as production

## The situation

The `db1.lab` playbook carries its values inside the file: service name, port,
database engine, connection limit. Last Friday someone edited that file to
point a run at production, ran it, and forgot to revert. The next colleague
pulled the repo and pushed production settings onto a test host. The values are
not the problem. Hardcoding them in one place, and **editing that place to
change a single run**, is.

You restructure it from the repo root, on your workstation.

Your mission:

1. Split the sources: keep the service identity in the play's **`vars:`**, move
   the database settings to an external file loaded by **`vars_files:`**.
2. Run it once with nothing on the command line, and confirm each variable
   resolves to the value coming from its own source.
3. Override two of them at run time with **`--extra-vars`**, without touching a
   single file.
4. Write the resolved values on `db1.lab` and read them back: only the two
   overridden ones moved. Then say which level wins, and why `vars_files:`
   (level 14) would beat the play's `vars:` (level 12) if both carried the same
   variable, and not the other way round.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/variables-base/ (in French)

## 🎯 Challenge: variables and override with `--extra-vars`

### ✅ Objective

You create **two files**:

1. `challenge/vars/db.yml`, the external variables file.
2. `challenge/solution.yml`, the playbook that targets **db1.lab** and loads
   that file with `vars_files:`.

The four variables and their starting value:

| Variable | Starting value | Where to declare it |
| --- | --- | --- |
| `service_name` | `default-service` | the play's `vars:` |
| `service_port` | `8000` | the play's `vars:` |
| `db_engine` | `postgresql` | `challenge/vars/db.yml` |
| `db_max_connections` | `100` | `challenge/vars/db.yml` |

The playbook writes the file `/tmp/challenge-vars.txt` on db1.lab, one line
per variable, in the `name=value` format, in the order of the table.

### 🧩 Stuck?

```bash
dsoxlab hint ecrire-code-variables-base
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🚀 Launch

#### First run, without `--extra-vars`

```bash
ansible-playbook labs/ecrire-code/variables-base/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/challenge-vars.txt"
```

You should read the four starting values of the table.

#### Second run, with `--extra-vars`

```bash
ansible-playbook labs/ecrire-code/variables-base/challenge/solution.yml \
    --extra-vars "service_name=production-api db_max_connections=500"
```

The file must contain:

```text
service_name=production-api
service_port=8000
db_engine=postgresql
db_max_connections=500
```

The two values passed on the command line replaced those of the play and of
the file. The other two did not move.

> 💡 **Pitfalls**:
>
> - **Format `--extra-vars "k1=v1 k2=v2"`**: the quotes around the whole set
>   are required, otherwise the shell splits the line. A value passed this way
>   always arrives as text. For a number, a list or a dict, pass JSON:
>   `--extra-vars '{"service_port": 9090}'`.
> - **The `vars_files:` path** starts from the playbook's folder,
>   `challenge/`. A file that cannot be found raises no error when the play
>   loads: the task that reads the variable fails, on `is undefined`.
> - **`vars_files:` (14)** is above **the play's `vars:` (12)**. Here the two
>   sources do not carry the same variables, so the question does not arise.
>   The `precedence-variables` lab stages that case.

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-variables-base
```

The tests read `/tmp/challenge-vars.txt` back on db1.lab after a run with
`--extra-vars "service_name=production-api db_max_connections=500"`. They
also check that the database settings really live in `challenge/vars/db.yml`,
loaded by `vars_files:`, and that the playbook is idempotent.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-variables-base
```

### 💡 Going further

- **One value for a whole group**: `group_vars/` gives a value to every host
  of a group. It sits below the play's `vars:` (level 12): the
  `precedence-variables` lab measures it.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/variables-base/challenge/solution.yml
   ```
