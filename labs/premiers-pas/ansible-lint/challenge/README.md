# The support folder on db1

## The situation

This is a training scenario. A colleague hands you `support.yml`, a playbook
that sets up the support folder on **db1.lab**. They say it "almost works".
Before you run it, you pass it through ansible-lint, and you add a setting
that will stop the next mistake from reaching production.

`dsoxlab run` put the playbook in `challenge/`. Work from that folder: it
holds its own git repository, and ansible-lint started from anywhere else
would pick up another configuration.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-lint/challenge
ansible-lint support.yml
```

## ✅ What is expected

1. **A fixed `support.yml`**: ansible-lint reports nothing, even with the
   strictest profile and module arguments checked. The playbook keeps its five
   tasks, in the same order: you fix them, you neither remove nor replace any.
2. **A `.ansible-lint` you write yourself**, next to `support.yml`: the
   strictest profile, and a misspelled module argument must **stop** the
   command, not just warn, and a correct playbook must pass. No rule is
   disabled in it: the check also tries a module with its short name and a
   task name in lowercase.
3. **No finding silenced**: no rule ignored or skipped, no `noqa` comment, no
   ignore file.
4. **On db1.lab, once the playbook has run**:

   | Item | Owner | Wanted permissions |
   | --- | --- | --- |
   | `/srv/support` | root, group root | root reads, writes and enters; nobody else has access |
   | `/srv/support/contacts.txt` | root, group root | root reads and edits; nobody else reads it |
   | `/srv/support/archives` | root, group root | root reads, writes and enters; nobody else has access |

   The content of `contacts.txt` does not change.
5. **A second run of the playbook ends with `changed=0`**, and no failure.

Run the playbook yourself, from `challenge/`, once the check passes:

```bash
ansible-playbook support.yml
```

## 🧪 Validation

```bash
dsoxlab check premiers-pas-ansible-lint
```

Six checks:

1. `support.yml` passes ansible-lint with the check's own settings (strictest
   profile, arguments checked, no warning allowed), and keeps its five tasks;
2. your `.ansible-lint` blocks: with it, a small playbook that writes `pth:`
   exits with `2`, so does a playbook with badly written permissions, and a
   clean playbook passes. A module with its short name and a task name in
   lowercase must also exit with `2`;
3. to 5. the permissions actually set on db1.lab;
6. a new run of `support.yml` ends with `changed=0` and `failed=0`.

Run your playbook before the check: checks 3 to 5 read db1.lab, then check 6
runs the playbook once more.

## 🧹 Reset

```bash
dsoxlab clean premiers-pas-ansible-lint
```

db1 goes back to having no `/srv/support`. `support.yml` and your
`.ansible-lint` are removed: `dsoxlab run` puts the starting playbook back.
