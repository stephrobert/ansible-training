# The review that keeps having the same argument

## The situation

Every pull request on the team's roles reopens the same debate: bare module
names, unnamed tasks, a `shell:` where a dedicated module exists, `yes` instead
of `true`. The reviewers are tired of being a linter. Then last month someone
committed a private key, and it sat in the history for three days before anyone
noticed. Style is negotiable in a review; a leaked key is not. Both belong to a
machine, and the machine should say no before the commit exists.

The full method is in the companion guide (in French):
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-lint-production-profile/

## 🎯 Challenge: bring a role up to the production profile

### ✅ Mission

Everything happens in `labs/tests/ansible-lint-production/`. The
`roles/webserver` role is shipped **deliberately faulty**: it works, but
`ansible-lint --profile production` finds thirteen violations in it. The three
configuration files are shipped as skeletons, with what is expected written in
comments.

1. **`.ansible-lint`**: the `production` profile, and `exclude_paths` for what
   the team does not write (`.cache/`, `.git/`, `molecule/`, `tests/`). No
   `skip_list`, no `warn_list`, no exclusion of `roles/`. Start with it: as long
   as `profile` is `???`, ansible-lint refuses to start
   (`Invalid configuration file`).
2. **`.yamllint`**: it extends the `default` configuration, and its `truthy`
   rule only accepts `true` and `false`. ansible-lint will tell you itself if
   settings are missing for it to accept this file.
3. **`.pre-commit-config.yaml`**: three hook repositories, each with a `rev`
   pinned to a version:
   - `detect-private-key`, from `pre-commit/pre-commit-hooks`;
   - `yamllint`, reading your `.yamllint` and running with `--strict`;
   - `ansible-lint`, with the `production` profile in its `args`.
4. **The role**: fix `roles/webserver/tasks/main.yml` until
   `ansible-lint --profile production roles/` exits with 0, **without changing
   what it does**: same six tasks, same package, same template, same home page,
   same open port, same service. No `# noqa`. The firewall task must
   tolerate one failure only: firewalld being absent.

### 🧩 Stuck?

```bash
dsoxlab hint tests-ansible-lint-production
```

Hints are progressive and **cost points**: the first one points you in a
direction, the last one unblocks you.

### 🚀 Check as you go

From `labs/tests/ansible-lint-production/`:

```bash
ansible-lint --profile production roles/
yamllint --strict -c .yamllint roles/
```

Both must exit with 0.

### 🧪 Automated validation

```bash
dsoxlab check tests-ansible-lint-production
```

The check really runs ansible-lint and yamllint again. It also runs ansible-lint
on a copy of the role with a neutral configuration: a role that only passes
thanks to an exclusion or a skipped rule is refused.

### 🧹 Start over

The challenge files are tracked by git in your clone of the training
repository. To get their shipped version back:

```bash
git restore labs/tests/ansible-lint-production/
```

### 💡 Going further

- `ansible-lint --fix` fixes part of the reported violations on its own (full module
  names, booleans). Reread the file after it.
