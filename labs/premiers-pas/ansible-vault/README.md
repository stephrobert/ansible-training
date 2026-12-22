# First steps with `ansible-vault`

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository is **self-contained**. Single prerequisite: the
> lab VMs must answer the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> If a machine does not answer, run `mise run provision` at the root of the
> repository (see the [root README](../../../README.md#installation)).

## 🧠 Reminder

🔗 [**First steps with Ansible Vault**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/premiers-pas-ansible-vault/) (in French)

A playbook that sets a password or an API token has to read the value from
somewhere. If the value sits in clear text in the repository, it ends up in
Git. `ansible-vault` encrypts a YAML file with AES-256 and a vault password.
The encrypted file can be committed, provided the vault password is strong
and stays out of the repository. `ansible-playbook` decrypts it when it
reads the variables.

| Need | Command |
| --- | --- |
| Encrypt an existing file | `ansible-vault encrypt coffre.yml` |
| Read without changing | `ansible-vault view coffre.yml` |
| Change | `ansible-vault edit coffre.yml` |
| Run a playbook that reads it | `ansible-playbook play.yml --vault-password-file .vault_password` |

Encrypting the file does not protect everything. The decrypted value ends up
in the file written on the target, and it can show up in the output of
`ansible-playbook`. This lab shows you both places. There is a third one,
shorter: `copy` with `content:` writes the value to a temporary file on the
controller (under `~/.ansible/tmp`), which it deletes after the transfer.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Create a vault password file only you can read, and check that Git
   ignores it.
2. Encrypt a YAML file, read it and change it without leaving it in clear text.
3. Consume an encrypted file with `vars_files:`.
4. Spot the option that prints a secret in the output, and hide it with
   `no_log: true`.

## 🔧 Preparation

The exercises happen in an `essai/` folder of the lab. The challenge happens
in `challenge/`.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-vault
mkdir essai
cd essai
```

In this folder, `ansible` and `ansible-playbook` use the repository
configuration: the inventory knows `db1.lab`. This configuration also adds a
date line under each `TASK` and a summary of task durations at the end of a
playbook. The date lines are removed from all the outputs below, the summary
from all but the first one.

## 📚 Exercise 1: a password only you can read

Create the password file, then look at its permissions:

```bash
echo "essai-du-cours" > .vault_password
ls -l .vault_password
```

`echo` leaves the value in your shell history. For a real password, write
the file with an editor.

Shortened output (the date is replaced by `…`):

```text
-rw-rw-r-- 1 you you 15 … .vault_password
```

Depending on your workstation, you may see `-rw-r--r--` instead. Everyone can read the file (`r` in the last column). Another account on the
machine could read the password and decrypt all your files. **Before reading
on**, write the command that makes it readable and writable by you only, and
predict what `ls -l` will print.

<details><summary>Answer</summary>

```bash
chmod 600 .vault_password
ls -l .vault_password
```

Shortened output:

```text
-rw------- 1 you you 15 … .vault_password
```

`6` gives read and write to the owner, the two `0` give nothing to the group
and to others.

</details>

This file must never go into Git. Check that the repository ignores it:

```bash
git check-ignore -v .vault_password
```

```text
.gitignore:374:labs/premiers-pas/ansible-vault/essai/	.vault_password
```

The command prints the rule that ignores it: here, the whole `essai/` folder
is ignored. If it printed nothing and exited with 1, the file could be
committed.

## 📚 Exercise 2: encrypt, read, change

Create `coffre.yml` with your editor:

```yaml
---
smtp_password: "Mail-Essai-42"
webhook_token: "whk_essai_0099"
```

Encrypt it:

```bash
ansible-vault encrypt coffre.yml --vault-password-file .vault_password
```

```text
Encryption successful
```

**Predict** the first two lines of the file, then check with
`head -2 coffre.yml`.

<details><summary>Answer</summary>

```text
$ANSIBLE_VAULT;1.1;AES256
37353235386664356432306331393237383364626262373465363666653162393861353530396334
```

The file was replaced in place. The `$ANSIBLE_VAULT;1.1;AES256` header tells
Ansible the content is encrypted, the rest is the encrypted content in
hexadecimal. Your characters will differ: encryption draws a random salt
every time.

</details>

Read the content without changing it:

```bash
ansible-vault view coffre.yml --vault-password-file .vault_password
```

The clear content shows up in the pager (`q` to quit). Run
`head -2 coffre.yml` again: the second line has not moved, `view` writes
nothing.

Now add a `smtp_port: 2525` line with `edit`:

```bash
ansible-vault edit coffre.yml --vault-password-file .vault_password
```

The editor set in `$EDITOR` opens on the clear content, `vi` if the variable
is not set. In `vi`: `i` to type, then `Esc`, `:wq` and `Enter` to save and
quit. Add the line, save, quit. **Predict**:
is the second line of `head -2 coffre.yml` the same as before?

<details><summary>Answer</summary>

No. `edit` decrypts the content into a temporary file, under
`~/.ansible/tmp/`, with mode `0600`. It opens your editor on that file, then
encrypts the result back into `coffre.yml` with a new salt, and deletes the
temporary file. The clear content did exist on your disk during the edit, but
in a file only you could read.

</details>

Check with `ansible-vault view` that `smtp_port: 2525` is there.

## 📚 Exercise 3: a playbook that reads the encrypted file

Create `essai.yml`:

```yaml
---
- name: Déposer la configuration SMTP sur db1
  hosts: db1.lab
  become: true
  gather_facts: false
  vars_files:
    - coffre.yml

  tasks:
    - name: Écrire /tmp/essai-smtp.conf
      ansible.builtin.copy:
        dest: /tmp/essai-smtp.conf
        content: |
          smtp_password={{ smtp_password }}
          webhook_token={{ webhook_token }}
        owner: root
        group: root
        mode: "0600"
```

`vars_files:` loads `coffre.yml` like any variables file. Its path is
relative to the playbook folder, not to the folder you run the command from. Ansible recognizes
the `$ANSIBLE_VAULT` header and decrypts the content in memory. **Predict**
what happens if you run the playbook without the password, then run it:

```bash
ansible-playbook essai.yml
```

<details><summary>Answer</summary>

First line of the output, path shortened:

```text
[ERROR]: Invalid vars_files file '…/essai/coffre.yml': Attempting to decrypt but no vault secrets found.
```

The exit code is 1 and no task runs. Without the password, Ansible refuses to
play rather than going on with missing variables.

</details>

Run the playbook again, giving it the password file. The option is in the
table of the reminder.

<details><summary>Answer</summary>

```bash
ansible-playbook essai.yml --vault-password-file .vault_password
```

</details>

Output:

```text
PLAY [Déposer la configuration SMTP sur db1] ***********************************

TASK [Écrire /tmp/essai-smtp.conf] *********************************************
changed: [db1.lab]

PLAY RECAP *********************************************************************
db1.lab                    : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0

TASKS RECAP ********************************************************************
===============================================================================
Écrire /tmp/essai-smtp.conf --------------------------------------------- 1.32s

PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 1 seconds
```

Look at what landed on db1:

```bash
ansible db1.lab -m ansible.builtin.command -a "ls -l /tmp/essai-smtp.conf"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/essai-smtp.conf"
```

Shortened output (without the `db1.lab | CHANGED | rc=0 >>` line):

```text
-rw-------. 1 root root 57 … /tmp/essai-smtp.conf
```

```text
smtp_password=Mail-Essai-42
webhook_token=whk_essai_0099
```

On the target, the secret is in clear text. That is expected: the application
that reads this file needs the value. Vault protects the file in the
repository, not the file written on the target. `owner`, `group` and
`mode: "0600"` protect the latter.

## 📚 Exercise 4: the output that shows the secret

Delete the file on db1, then run again with `-v`:

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/essai-smtp.conf state=absent"
ansible-playbook essai.yml --vault-password-file .vault_password -v
```

**Before looking**, predict whether `Mail-Essai-42` shows up in the output.

<details><summary>Answer</summary>

No. `-v` prints the result of the `copy` module: checksum, size, permissions,
and the path of the temporary file the content went through on db1. Not the
content.

Shortened output (`…` replaces part of the result):

```text
changed: [db1.lab] => {"changed": true, "checksum": "f98fc7ab22e3ee642af5ef93233f18a57b72f6e0", "dest": "/tmp/essai-smtp.conf", … "size": 57, "src": "/home/ansible/.ansible/tmp/ansible-tmp-…/.source.conf", "state": "file", "uid": 0}
```

</details>

The option that shows the content is `--diff`: it prints what a task changes
in a file. Run:

```bash
ansible-playbook essai.yml --vault-password-file .vault_password --diff
```

**Before running it**, predict whether `Mail-Essai-42` shows up this time.

<details><summary>Answer</summary>

No. The result is `ok`, with no diff: the file on db1 is already right, there
is nothing to change, so nothing to show.

</details>

To force a change without touching db1,
run in `--check` mode (nothing is changed) and replace the value with `-e`,
which wins over `vars_files:`:

```bash
ansible-playbook essai.yml --vault-password-file .vault_password --check --diff -e smtp_password=autre-valeur
```

```text
TASK [Écrire /tmp/essai-smtp.conf] *********************************************
--- before: /tmp/essai-smtp.conf
+++ after: /tmp/essai-smtp.conf
@@ -1,2 +1,2 @@
-smtp_password=Mail-Essai-42
+smtp_password=autre-valeur
 webhook_token=whk_essai_0099

changed: [db1.lab]
```

Both secrets are on screen: the old password and the token. In a CI job, this
output is kept in the logs.

Add `no_log: true` to the task, at the same level as `ansible.builtin.copy:`
and not inside it: it is a task keyword, not a module parameter. **Predict**
what the same command prints, then run it again.

<details><summary>Answer</summary>

```text
TASK [Écrire /tmp/essai-smtp.conf] *********************************************
changed: [db1.lab]
```

No more diff. With `-v`, the result is replaced by
`"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result"`.
The challenge test runs exactly this check, with a test value for
`app_db_password`.

</details>

## 📚 Exercise 5: clean up

Remove the file from db1 and the scratch folder:

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/essai-smtp.conf state=absent"
cd ..
rm -r essai
ansible db1.lab -m ansible.builtin.stat -a "path=/tmp/essai-smtp.conf"
```

The last command exits with 0 and prints `"exists": false`.

## 🤔 Questions to think about

1. Your `.vault_password` leaked. What do you do, and in which order? Think
   about the files already committed with the old password.
2. A colleague suggests putting `no_log: true` on every task of the playbook.
   What do you lose the day a task fails?
3. The file written on the target is in clear text. What prevents another
   account on db1 from reading it?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`ANSIBLE_VAULT_PASSWORD_FILE`**: environment variable that saves you from
  repeating `--vault-password-file` on every command.
- Lab `vault-chiffrer-fichier-variable`: encrypt a single variable with
  `!vault` instead of a whole file.
- Lab `vault-id-multiples`: one password per environment.
- Lab `vault-dans-roles`: encrypted secrets in a role.
- Labs `vault-integration-hashicorp` and `vault-integration-passbolt`: read
  secrets from an external manager.
