# "I changed the value and nothing happened"

## The situation

Two hours lost yesterday. A colleague set the value in the vars file, ran the
playbook against **db1.lab**, and got the old one. Set it again, in another
file: same result. They ended up editing the play itself, which is precisely
what nobody wants in the repo. Ansible resolves one variable name across
**twenty-two levels**, and there is nothing mysterious about it: you either
know the order or you spend your afternoons fighting it. You settle the
question experimentally, from **control-node.lab**.

Your mission:

1. Declare the **same variables** in the play's `vars:` and in a file loaded
   by `vars_files:`.
2. Run it overriding only one of them with **`--extra-vars`**, and record the
   resolved values on db1.
3. Explain each value you get by the level of its source, instead of
   memorising it.
4. Say why `--extra-vars` is the right tool for a one-off override and the
   wrong one for a permanent setting.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/precedence-variables/ (in French)

## 🎯 Challenge: two duels to settle

### ✅ Objective

Two variables, `winner` and `duel`, are declared **in both places**, with
these values:

| Variable | In the play's `vars:` | In `challenge/vars/loader.yml` |
| --- | --- | --- |
| `winner` | `play_vars` | `vars_files` |
| `duel` | `play_vars` | `vars_files` |

You create **two files**:

1. `challenge/vars/loader.yml`, which carries both variables.
2. `challenge/solution.yml`, a play that targets **db1.lab** with
   `become: true`, declares both variables in its `vars:`, loads
   `vars/loader.yml` with `vars_files:`, and writes the file
   `/tmp/precedence-result.txt` with two lines in the `name=value` format:
   `winner=…` then `duel=…`. The file has mode `"0644"`.

The playbook runs with `--extra-vars` on **`winner` only**. Nobody passes
`duel` on the command line: that duel plays out on its own, between the play
and the file.

### 🚀 Launch

**Before running it**, write down the two values you expect, with the level
that justifies each.

```bash
ansible-playbook labs/ecrire-code/precedence-variables/challenge/solution.yml \
    --extra-vars "winner=extra_vars_wins"
```

Read the result:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/precedence-result.txt"
```

Compare with your prediction. If a value surprises you, find its level in the
course table before running the tests.

> 💡 **Pitfalls**:
>
> - **Declare each variable in both places.** A variable written in a single
>   file proves nothing: it has no competitor. The tests read your two files
>   and reject it.
> - **The writing order in the play does not matter.** Placing `vars_files:`
>   before or after `vars:` does not change the result.

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-precedence-variables
```

The tests run your `solution.yml` with `--extra-vars
"winner=extra_vars_wins"`, then read `/tmp/precedence-result.txt` back on
db1.lab, your two files, and the playbook's idempotence.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-precedence-variables
```

### 💡 Going further

- **Without `--extra-vars`**: run it again without the option and predict the
  new value of `winner` before reading the file.
- **Making a value set in the play win**: which level, above `vars_files:`,
  can a task of the play use? The course measures one.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/precedence-variables/challenge/solution.yml
   ```
