# Tests written after the code always agree with the code

## The situation

The team's roles are all tested, and the tests never catch anything. The reason
is visible in the git history: the tasks are written first, the assertions are
written afterwards, and they end up describing what the code happens to do
rather than what was asked for. You are starting a new `users` role, and this
time the order is reversed: nothing gets written until a test demands it.

Your mission, from the project directory:

1. Write the **assertions first**, on a role whose tasks do not exist yet, and
   run the cycle to watch them fail. A test that has never failed proves nothing.
2. Declare the role's input contract before its code: the shape and type of the
   list of users to create, so a bad call is rejected up front.
3. Only then write the **minimum** tasks that turn the assertions green, looping
   over the requested users rather than hardcoding any of them.
4. Refactor the role once green, and use the suite as your safety net: it must
   stay green through the rewrite, or it was never protecting you.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-tdd-cycle/ (in French)

## 🎯 Challenge: a real TDD cycle with Molecule

### ✅ Mission

The `users` role ships with its contract (`meta/argument_specs.yml`,
`defaults/main.yml`) and its input data: `converge.yml` creates alice with
`/bin/zsh` and the `wheel` group, bob with `/bin/bash`, and carol with no
shell given. Two files are empty, and you write them in this order:

1. **Tests first**: `molecule/default/verify.yml`. At least four
   `ansible.builtin.assert` tasks, each with `that:` and `fail_msg:`,
   covering alice's shell and group, bob and carol. Run `molecule converge`
   then `molecule verify`: verify must fail, since the role does nothing yet.
2. **Then the role**: `roles/users/tasks/main.yml`. A loop over
   `users_to_create` with `ansible.builtin.user`. The shell comes from the
   element, otherwise from `users_default_shell`. Groups are added without
   removing the ones the user already has (`append: true`). Run
   `molecule converge` and `molecule verify` again until green.
3. **Clean up**: a `loop_control` with a `label`, for example, while keeping
   `molecule test` green, idempotence included.

Do not change `converge.yml` or `meta/argument_specs.yml`: they are the data
and the contract your tests describe.

### 🧩 Stuck?

```bash
dsoxlab hint molecule-tdd-cycle
```

Hints are progressive and **cost points**: the first one points you in the
right direction, the last one unblocks you.

### 🧪 Validation

From `labs/molecule/tdd-cycle/`, first run the full cycle:

```bash
molecule test
```

Then have the lab checked:

```bash
dsoxlab check molecule-tdd-cycle
```

The check verifies that `verify.yml` has at least four assertions that name
alice, bob, carol, `/bin/zsh` and `wheel`, that the role's task loops over
`users_to_create` with the `users_default_shell` fallback and
`append: true`, and that `converge.yml` has not been weakened. It then runs
`molecule syntax`, then `molecule test` on a fresh instance.

### 🧹 Reset

```bash
dsoxlab clean molecule-tdd-cycle
```

### 💡 Going further

- Add a `dave` user in `converge.yml`. Which test do you write first, and
  what should `molecule verify` show before the role changes?
- The tests/testinfra lab writes the same checks in Python with testinfra.
