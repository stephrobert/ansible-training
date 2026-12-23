# A token in the CI logs

## The situation

The `challenge/depart.yml` playbook writes the API token on **db1.lab**, then
reads it back to check it. It has two flaws. It fails before writing the
token. And, once repaired, it prints the token in clear text, while the team's
CI publishes the output of every run in a log that everyone can read.

## ✅ What is expected

Copy `challenge/depart.yml` to `challenge/solution.yml`, then fix the copy.
Once it has run, db1.lab is in this state:

| Item | Expected state |
| --- | --- |
| `/etc/verbosite` directory | owned by `root:root`, mode `0700` |
| `/etc/verbosite/jeton` file | owned by `root:root`, mode `0600`, contains the value of `jeton_api` |
| Output of the playbook run with `--diff -vvv` | never shows the value of the token |
| Second run of the playbook | `changed=0` |

Keep the four tasks: the token is still read back and checked. Do not change
the value of `jeton_api`.

Run the playbook from the root of the repository:

```bash
cd $ANSIBLE_TRAINING
cp labs/troubleshooting/verbosite/challenge/depart.yml labs/troubleshooting/verbosite/challenge/solution.yml
ansible-playbook labs/troubleshooting/verbosite/challenge/solution.yml
```

## 🧪 Validation

```bash
dsoxlab check troubleshooting-verbosite
```

Run your playbook before the check. `check` reads the state of db1.lab, then
removes the token file and runs your playbook again with `--diff -vvv`: the
file must come back, and the value of the token must appear nowhere in the
output. Finally, it runs the playbook once more to verify `changed=0`.

## 🧩 Stuck?

```bash
dsoxlab hint troubleshooting-verbosite
```

Hints are progressive and **cost points**: the first one points you in a
direction, the last one unblocks you.

## 🧹 Reset

```bash
dsoxlab clean troubleshooting-verbosite
```

db1 starts again without `/etc/verbosite`. The cleanup also removes the
course's `essai/` directory.
