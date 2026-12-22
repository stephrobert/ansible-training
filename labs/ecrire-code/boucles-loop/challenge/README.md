# Three accounts requested, one already revoked

## The situation

HR sent the list: three accounts to create on **db1.lab**, each with its own
shell. Between the request and today, one of them was revoked: the person
never joined. The list still carries all three, with a flag saying which are
active, because that list is the source of truth and nobody is allowed to trim
it by hand. Your playbook must read the flag, not the length.

You write `challenge/solution.yml` in the repository, on your workstation.
The playbook targets **db1.lab**, and the tests run it from the repository
root.

The full method is in the companion guide:
https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/

## ✅ Mission

Write `challenge/solution.yml`. It targets **db1.lab** and carries this list
in its variables, unchanged:

```yaml
challenge_users:
  - { name: chal_alice, shell: /bin/bash, enabled: true }
  - { name: chal_bob, shell: /bin/zsh, enabled: false }
  - { name: chal_charlie, shell: /bin/sh, enabled: true }
```

After it runs, db1.lab is in this state:

1. **`chal_alice` and `chal_charlie` exist**, each with the shell its line
   asks for: `/bin/bash` for one, `/bin/sh` for the other.
2. **`chal_bob` does not exist.** The account is there at the start, left by a
   run that predates the revocation. Your playbook removes it.
3. **`/tmp/loop-result.txt` contains `chal_alice,chal_charlie`**: the active
   accounts, in alphabetical order, separated by a comma.
4. **A second run of the playbook changes nothing**: the `PLAY RECAP` shows
   `changed=0`.

Two good practices are not graded by the tests, but a reviewer expects them:
the file text is derived from the list with filters, not retyped, and each
iteration is shown under the account name, not under the whole dict.

The moves are those of exercises 2 to 4 of the course. The module changes:
`ansible.builtin.user` instead of `ansible.builtin.group`. Exercise 3 had you
find the option that also removes the home directory.

## 🚀 Launch

From the root of the repository:

```bash
ansible-playbook labs/ecrire-code/boucles-loop/challenge/solution.yml
```

Check the accounts and their shell, the last field of each line:

```bash
ansible db1.lab -m ansible.builtin.command -a "getent passwd chal_alice chal_charlie"
```

```text
db1.lab | CHANGED | rc=0 >>
chal_alice:x:1003:1003::/home/chal_alice:/bin/bash
chal_charlie:x:1004:1004::/home/chal_charlie:/bin/sh
```

The user numbers may differ on your side. The same command on `chal_bob` must
fail with `rc=2`: `getent` does not find the account.

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/loop-result.txt"
```

## 🧩 Stuck?

```bash
dsoxlab hint ecrire-code-boucles-loop
```

Each hint costs points on the final score.

## 🧪 Validation

```bash
dsoxlab check ecrire-code-boucles-loop
```

The tests check that `chal_alice` and `chal_charlie` exist, the shell of each,
that `chal_bob` is absent, the content of `/tmp/loop-result.txt`, and that a
second run of your playbook changes nothing.

## 🧹 Start over

```bash
dsoxlab clean ecrire-code-boucles-loop
```

Removes the three accounts, the summary file, and what the course exercises
created (`/tmp/loop-*.txt`, `atelier_*` groups).

## 💡 Going further

- **`with_items`**: older syntax, still valid. The Ansible documentation
  recommends `loop:` for most use cases. The lab "Legacy with_* loops:
  migrating to loop" shows the migration.
- **`loop_control: pause: 2`**: adds a delay between each iteration, useful to
  avoid overloading a third-party API.
- **`loop_control: extended: true`**: exposes `ansible_loop.index`,
  `ansible_loop.first` and `ansible_loop.last` (counter, first, last).
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml
   ```
