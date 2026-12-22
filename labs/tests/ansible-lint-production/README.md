# `ansible-lint` with the production profile, and pre-commit

> 💡 **Landing directly on this lab without having done the previous ones?**
> This lab touches no VM: everything happens on your machine. You need three
> tools, installed with `pipx`:
>
> ```bash
> pipx install ansible-lint==26.11.1
> pipx install yamllint==1.38.0
> pipx install pre-commit==4.7.0
> ```
>
> `pipx install ansible-lint` also installs `ansible-core` in the same
> environment. The last exercise downloads hooks from GitHub: it needs Internet
> access. It also creates a commit: your git identity must be set
> (`git config user.name` and `git config user.email` each print a value).

## 🧠 Recap

🔗 [**ansible-lint in production mode**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-lint-production-profile/) (in French)

`ansible-lint` reads your playbooks and roles and reports what is likely to go
wrong: a module called by its short name, an unnamed task, a badly written file
mode, a command that always reports "changed". Each report carries the name of
a rule, for example `fqcn[action-core]`, and each rule has its own
documentation page.

Rules are grouped into **six profiles**, from the most lenient to the
strictest: `min`, `basic`, `moderate`, `safety`, `shared` and `production`.
Each profile takes every rule of the previous one and adds more.
`ansible-lint -P` prints the full list. The tool itself describes `production`
as the level required for content to be accepted as validated or certified
content in Ansible Automation Platform.

Two other tools complete the chain:

- **yamllint** checks YAML as YAML (indentation, ambiguous booleans, long
  lines), without knowing anything about Ansible;
- **pre-commit** runs these checks on every `git commit` and refuses the commit
  while a check fails.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Read an `ansible-lint` report and find the rule behind each line.
2. Set the profile and the exclusions in an `.ansible-lint` file.
3. Write a `.yamllint` that turns a warning into an error.
4. Wire these checks into pre-commit, with a hook that blocks private keys.

## 🔧 Setup

The exercises happen in a scratch directory, outside the training repository.
The challenge happens in the lab directory.

```bash
mkdir ~/essai-lint
cd ~/essai-lint
git init
```

The git repository serves two purposes: `ansible-lint` uses it to find where
your project starts, and pre-commit needs it in exercise 5.

## 📚 Exercise 1: read a report

Create `~/essai-lint/site.yml` with this content. It works, but it was written
in a hurry:

```yaml
---
- name: Préparer le poste
  hosts: localhost
  gather_facts: no
  tasks:
    - lineinfile:
        path: /tmp/essai-lint.conf
        line: niveau=essai
        create: yes
        mode: 600

    - name: Lire le compte courant
      command: whoami
```

**Before running the tool**, write down what looks wrong to you in this file.
Then run:

```bash
ansible-lint site.yml
```

Output (the text may wrap differently depending on your terminal width):

```text
WARNING  Listing 7 violation(s) that are fatal
yaml[truthy]: Truthy value should be one of [false, true]
site.yml:4

fqcn[action-core]: Use FQCN for builtin module actions (lineinfile).
site.yml:6:7 Use `ansible.builtin.lineinfile` or `ansible.legacy.lineinfile` instead.

name[missing]: All tasks should be named.
site.yml:6 Task/Handler: lineinfile path=/tmp/essai-lint.conf line=niveau=essai create=True mode=600

risky-octal: `mode: 600` should have a string value with leading zero `mode: "01130"` or use symbolic mode.
site.yml:6 Task/Handler: lineinfile path=/tmp/essai-lint.conf line=niveau=essai create=True mode=600

yaml[truthy]: Truthy value should be one of [false, true]
site.yml:9

no-changed-when: Commands should not change things if nothing needs doing.
site.yml:12 Task/Handler: Lire le compte courant

fqcn[action-core]: Use FQCN for builtin module actions (command).
site.yml:13:7 Use `ansible.builtin.command` or `ansible.legacy.command` instead.

Read documentation for instructions on how to ignore specific rule violations.

# Rule Violation Summary

  1 name profile:basic tags:idiom
  2 yaml profile:basic tags:formatting,yaml
  1 risky-octal profile:basic tags:formatting
  1 no-changed-when profile:basic tags:command-shell,idempotency
  2 fqcn profile:basic tags:formatting

Failed: 7 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
```

🔍 **Observation**: each report gives the rule, then the file and the line.
Compare with your list. The `risky-octal` case is worth a closer look: without
quotes, YAML reads `600` as the decimal integer 600, which is `1130` in octal.
The file would not get the `rw-------` permissions you thought you asked for.

Now run it again with the `basic` profile. **Predict first**: will there be
more or fewer reports, and which ones will remain?

```bash
ansible-lint --profile basic site.yml
```

Three remain: the two `yaml[truthy]` and the `name[missing]`. The last line
says so:

```text
Failed: 3 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'basic' was required, but 'min' profile passed.
```

The profile does not change your file: it chooses which rules apply. With no
option and no configuration file, the tool applies all its rules and tells you
which profile the file reaches (`min` here).

## 📚 Exercise 2: set the profile in `.ansible-lint`

Passing `--profile` on every command relies on everyone's memory. The profile
is declared once in an `.ansible-lint` file at the root of the project, which
the tool reads on its own.

Create `~/essai-lint/.ansible-lint`. It starts with `---` and holds a single
key: `profile`, with the value `basic`. Then run the tool **without any
argument**:

```bash
ansible-lint
```

Without an argument, the tool walks the whole project. You should find the
three reports from exercise 1 and, on the last line, `Profile 'basic' was
required`.

Now add an old file that nobody maintains. Create the `~/essai-lint/brouillon/`
directory and, inside it, `vieux.yml`:

```yaml
---
- hosts: all
  tasks:
    - shell: echo ancien
```

Run `ansible-lint` again. The report now counts **6** reports, three of them in
`brouillon/vieux.yml`.

To take a directory out of the check, `.ansible-lint` accepts the
`exclude_paths` key, which takes a list of paths. Add it with `brouillon/` as
its only item, then run again. **Predict** the number of reports before
looking.

Finally, switch `profile` to `production` and run again. The last line must be:

```text
Failed: 7 failure(s), 0 warning(s) in 2 files processed of 2 encountered. Profile 'production' was required, but 'min' profile passed.
```

🔍 **Observation**: `exclude_paths` is for what you do not write (caches,
downloaded dependencies, generated files). Using it to hide your own red code
amounts to switching off the alarm. Same for the `skip_list` and `warn_list`
keys, which skip or downgrade rules: a skipped finding is not a fixed one.

## 📚 Exercise 3: fix until green

Fix `site.yml` until `ansible-lint` exits with 0, guided only by the messages.
Run the tool after each fix and watch the count go down. A few pointers:

- a YAML boolean is written `true` or `false`;
- the `fqcn[action-core]` message gives you the full name to write;
- a file mode is written as a string, in quotes, with the leading zero;
- the `ignore-errors` rule, which you will meet in the challenge, refuses a
  task that ignores all its errors: you state which one is tolerated, with
  `register` then `failed_when`;
- a task that only reads has changed nothing: the `changed_when` key lets you
  say so.

The playbook's behaviour must not change: same file, same line, same command.
When everything is fixed:

```text
Passed: 0 failure(s), 0 warning(s) in 2 files processed of 2 encountered. Profile 'production' was required, and it passed.
```

Check that the playbook still runs:

```bash
ansible-playbook site.yml
```

The play targets `localhost`: with no inventory, Ansible warns that it only uses
the local machine (`No inventory was parsed, only implicit localhost is
available`). The `PLAY RECAP` must end with `failed=0`, and the
`/tmp/essai-lint.conf` file must exist with `-rw-------` permissions.

## 📚 Exercise 4: yamllint, from warning to error

Create `~/essai-lint/reglages.yml`:

```yaml
---
actif: yes
journal: no
```

Run yamllint, then print its exit code:

```bash
yamllint reglages.yml
echo $?
```

Both lines are reported as `warning` (rule `truthy`), and the exit code is
**0**: a warning does not make yamllint fail. **Predict** the exit code with
the `--strict` option, then check:

```bash
yamllint --strict reglages.yml
echo $?
```

`--strict` makes yamllint fail on the slightest warning: the exit code is 2.

The other way to make a rule blocking is to set it in a `.yamllint` file.
Create `~/essai-lint/.yamllint`: it starts with `---`, declares
`extends: default` to start from the default rules, then a `rules` key. Under
`rules`, set the `truthy` rule with `level: error`. Run `yamllint reglages.yml`
again without `--strict`: the lines become `error` and the exit code is 1.

Now run `ansible-lint`. It reads your `.yamllint` too, and it disagrees:

```text
WARNING  Found incompatible custom yamllint configuration (.yamllint), please either remove the file or edit it to comply with:
  - comments.min-spaces-from-content must be 1
  - comments-indentation must be false
  - braces.max-spaces-inside must be 1
  - octal-values.forbid-implicit-octal must be true
  - octal-values.forbid-explicit-octal must be true.

Read https://docs.ansible.com/projects/lint/rules/yaml/ for more details regarding why we have these requirements. Fix mode will not be available.
```

The last line matters: as long as this warning stays, `ansible-lint --fix` is
disabled.

Add these five settings under `rules` in your `.yamllint`. For `comments`,
`braces` and `octal-values`, follow the shape of `truthy`: the rule, then its
options below it. `comments-indentation` is set directly:
`comments-indentation: false`. Run `ansible-lint` again until
the warning disappears. Finally fix `reglages.yml` with `true` and `false`:
`yamllint --strict reglages.yml` and `ansible-lint` must both exit with 0.

🔍 **Observation**: in YAML 1.1, `yes`, `no`, `on` and `off` are booleans. A
`journal: no` meant as the string "no" becomes `False`. Accepting only `true`
and `false` removes that trap. You will need it in the challenge: the `truthy`
rule accepts an `allowed-values` option, which sets the list of accepted values
(see the rule's page in the yamllint documentation).

## 📚 Exercise 5: pre-commit blocks a private key

A check you run when you think of it ends up never being run. pre-commit ties it
to `git commit`. Create `~/essai-lint/.pre-commit-config.yaml`:

```yaml
---
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: detect-private-key
      - id: check-yaml
```

`rev` pins the version of the hook repository. Without it, the same commit
could pass today and fail tomorrow without a single line of your project
changing.

Install the hook in your scratch repository, then create a fake key:

```bash
pre-commit install
ssh-keygen -t ed25519 -N "" -f cle-essai
```

Add everything and try a commit. **Predict** what will happen:

```bash
git add .
git commit -m "Premier essai"
```

On the first run, pre-commit downloads and installs the hooks, then:

```text
detect private key.......................................................Failed
- hook id: detect-private-key
- exit code: 1

Private key found: cle-essai

check yaml...............................................................Passed
```

The commit did not happen. `detect-private-key` reads the content of the files,
not their name: the same key renamed to `notes.txt` is blocked the same way.
Remove both key files, then run `git add .` and the same `git commit` again.
Both hooks pass and the commit is created.

🔍 **Observation**: a committed key stays in the git history even after it is
deleted. The only safe fix is then to revoke it. The hook keeps you from getting
there.

Now add yamllint. In `.pre-commit-config.yaml`, declare a second repository
under `repos`: `https://github.com/adrienverge/yamllint`, with `rev: v1.38.0`
and the `yamllint` hook. A hook accepts an `args` key, the list of options
passed to the tool. Give it your rules file (`-c .yamllint`) and `--strict`, so
that a warning blocks the commit too.

Put `actif: yes` back in `reglages.yml`, then run `git add .` and
`git commit -m "Hook yamllint"`. **Predict** which hook will fail. On the first
run, pre-commit first installs the yamllint hook, then:

```text
detect private key.......................................................Passed
check yaml...............................................................Passed
yamllint.................................................................Failed
- hook id: yamllint
- exit code: 1

reglages.yml
  2:8       error    truthy value should be one of [false, true]  (truthy)
```

`git log --oneline` still only shows "Premier essai": nothing was committed.
Put `true` back, run `git add .` and the same `git commit` again: all three
hooks pass.

The hook only lives in this repository's `.git/hooks/`: everyone who clones a
project has to run `pre-commit install` once. To check everything at once,
without a commit, there is `pre-commit run --all-files`.

## 🧹 Cleanup

```bash
cd ~
rm -rf ~/essai-lint
rm -f /tmp/essai-lint.conf
```

The downloaded hooks stay in the pre-commit cache (`~/.cache/pre-commit`),
shared by all your projects. `pre-commit clean` empties it completely if you
want the space back.

## 🔍 Things to remember

- The profile is declared in `.ansible-lint`, not in a command: your machine,
  the hook and the CI then apply the same rule.
- `exclude_paths` sets aside what you do not write, never your own code.
- yamllint only blocks on a warning with `--strict` or `level: error`.
- ansible-lint requires five specific settings in a custom `.yamllint`, and it
  lists them itself.
- pre-commit pins its hooks with `rev` and only protects the repositories where
  `pre-commit install` was run.

## 🤔 Questions to think about

1. Your team wants to jump straight from the `basic` profile to `production` on
   a repository with fifty roles. Which intermediate profile would you pick
   first, and how will you read it in the report?
2. A colleague suggests adding `risky-octal` to `skip_list` "while we fix it".
   What does that change for the files your roles drop on the servers?
3. The pre-commit hook only runs where it was installed. What must be added so
   that a contributor without the hook cannot merge red code?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`ansible-lint --fix`** rewrites the file: on the `site.yml` of exercise 1,
  it writes the full module names and replaces `yes` with `true`, but it does
  not name the tasks, fix the mode or add `changed_when`. Always reread the
  file after it.
- **`pre-commit autoupdate`** moves each `rev` to the latest published version
  of the hook repository. Review it before committing, like a dependency
  update.
- **In-house rules**: `ansible-lint -r <directory>` loads rules written in
  Python, for example to forbid a module in your company.
