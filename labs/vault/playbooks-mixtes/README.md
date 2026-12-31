# Lab 80: mixed playbooks, one main.yml and one vault.yml per group

> **Prerequisites**: `ansible all -m ansible.builtin.ping` answers `pong` on
> the 4 VMs.

## Reminder

[**Mixed playbooks (clear + encrypted)**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/playbooks-mixtes/) (in French)

Each inventory group gets two files in `group_vars/<group>/`:

- `main.yml`, in clear text, for the public configuration (port, version,
  environment);
- `vault.yml`, encrypted as a whole by `ansible-vault`, for the secrets.

Ansible reads every file of a group's directory for the hosts of that group,
encrypted or not. The playbook loads nothing itself: it uses `{{ http_port }}`
and `{{ vault_admin_token }}` the same way.

Variables from encrypted files carry the **`vault_`** prefix. Reading a
playbook, you know without opening anything that a variable comes from an
encrypted file.

This split has three concrete effects. Changes to `main.yml` can be read and
reviewed in Git without the password. A leaked secret is changed in its group's
file only. And the password only serves those who run playbooks or change
secrets.

## Objectives

By the end of this lab, you will be able to:

1. Create a vault password in a protected file that Git ignores.
2. Give a group a clear-text `main.yml` and a `vault.yml` encrypted as a whole.
3. Use both in a playbook, without `vars_files`.
4. Predict what happens without the password, and when a variable is defined
   in both files.

## Preparation

```bash
dsoxlab run vault-playbooks-mixtes
cd $ANSIBLE_TRAINING/labs/vault/playbooks-mixtes
ls inventory/group_vars/*
cat inventory/group_vars/all/main.yml
```

The lab provides the inventory (`inventory/hosts.yml`) and the `main.yml` files
of the `all` and `webservers` groups. The `vault.yml` files do not exist yet:
writing them is part of the work.

All the commands of this lab run from this directory. The course works on the
`dbservers` group (db1.lab). The challenge works on the `all` and `webservers`
groups (web1.lab).

## Exercise 1: the vault password

Ansible reads the password from a file passed with `--vault-password-file`.
You never type it on the command line.

```bash
openssl rand -base64 32 > .vault_password
chmod 600 .vault_password
```

This file must never go into Git. Check that it is ignored, and by which rule:

```bash
git check-ignore -v .vault_password
```

The command prints the line of the repository's `.gitignore` that excludes it.
If it printed nothing, the file could be committed.

## Exercise 2: one group, two files

Create the `inventory/group_vars/dbservers/` directory, then two files.

`main.yml`, the public configuration:

```yaml
db_port: 5432
db_name: cours
```

`vault.yml`, the secret, with the `vault_` prefix:

```yaml
vault_db_password: "CoursDbPass-2026"
```

This `vault.yml` is still in clear text. Encrypt it with `ansible-vault
encrypt` and your password file, then compare the first line of both files with
`head -1`.

<details><summary>Answer</summary>

```bash
ansible-vault encrypt --vault-password-file=.vault_password inventory/group_vars/dbservers/vault.yml
head -1 inventory/group_vars/dbservers/vault.yml
head -1 inventory/group_vars/dbservers/main.yml
```

```text
$ANSIBLE_VAULT;1.1;AES256
db_port: 5432
```

</details>

Read the secret back without decrypting it on disk:

```bash
ansible-vault view --vault-password-file=.vault_password inventory/group_vars/dbservers/vault.yml
```

The value above is fictitious. For a real secret, `ansible-vault create` opens
an editor and saves an encrypted file directly: the value never goes through a
clear-text file or the shell history.

## Exercise 3: a playbook that mixes both

Create `playbook.yml` in the lab directory and complete it. It writes on
db1.lab the public values and only the **length** of the secret.

```yaml
---
- name: Playbook mixte du cours
  hosts: ???
  become: true
  gather_facts: false
  tasks:
    - name: Poser un fichier qui combine variables claires et chiffrées
      ansible.builtin.copy:
        dest: /tmp/playbook-mixte.txt
        mode: "0600"
        content: |
          deployment_environment: {{ deployment_environment }}
          db_name: {{ ??? }}
          db_port: {{ ??? }}
          vault_db_password length: {{ ??? }}
      no_log: true
```

`deployment_environment` comes from `group_vars/all/main.yml`. `no_log: true`
hides the details of the task result, even with `-v`.

Run it twice:

```bash
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password playbook.yml
```

The first run answers `changed`, the second `ok`. Print the file it wrote:

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -b -m ansible.builtin.command -a "cat /tmp/playbook-mixte.txt"
```

<details><summary>One solution</summary>

```yaml
  hosts: dbservers
  ...
          db_name: {{ db_name }}
          db_port: {{ db_port }}
          vault_db_password length: {{ vault_db_password | length }}
```

The file holds `deployment_environment: production`, `db_name: cours`,
`db_port: 5432` and `vault_db_password length: 16`. The playbook names no
variable file: Ansible read the three files that apply to db1.lab.

</details>

## Exercise 4: without the password

Before running them, predict the result of these two commands, which have no
`--vault-password-file`. The second one uses no variable.

```bash
ansible-playbook -i inventory/hosts.yml playbook.yml
ansible db1.lab -i inventory/hosts.yml -m ansible.builtin.ping
```

<details><summary>Answer</summary>

Both fail, with return code 4:

```text
[ERROR]: Attempting to decrypt but no vault secrets found.
```

Ansible loads the host's variables before running anything, so it decrypts
`dbservers/vault.yml` even for a `ping`. Reading `main.yml` needs no password.
Running anything on a host whose group has a `vault.yml` does.

</details>

## Exercise 5: the same variable in both files

A colleague adds this line to `dbservers/main.yml` by mistake:

```yaml
vault_db_password: "clair"
```

Predict the length this command prints, then run it:

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -m ansible.builtin.debug -a "msg={{ vault_db_password | length }}"
```

<details><summary>Answer</summary>

`16`, the length of the value in `vault.yml`. Ansible reads the files of a
`group_vars/<group>/` directory in alphabetical order, and the last one read
wins: `vault.yml` comes after `main.yml`. Nothing reports the duplicate, which
is why the `vault_` prefix matters: it has no business in a `main.yml`.

</details>

Remove the line you added.

## Cleanup

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -b -m ansible.builtin.file -a "path=/tmp/playbook-mixte.txt state=absent"
rm -r inventory/group_vars/dbservers
rm playbook.yml
```

Keep `.vault_password`: the challenge uses it.

## Reflection questions

1. Why prefix encrypted variables with `vault_`, when Ansible ignores it?
2. A web servers' secret has leaked. Which files do you change, and what stays
   the same?
3. Why one file per group, rather than every secret in `all/vault.yml`?

## Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) applies the same
split to the `all` and `webservers` groups, and proves on web1.lab that the
four variable sources reach the same play.

```bash
dsoxlab challenge vault-playbooks-mixtes
dsoxlab check vault-playbooks-mixtes
```

## Going further

- **Rotation**: `ansible-vault edit` changes a `vault.yml` without leaving it
  in clear text on disk. `ansible-vault rekey` changes the password of files
  that are already encrypted.
- **Several passwords** (lab 79): one password per environment with
  `--vault-id`.
- **Inside a role** (lab 81): `defaults/main.yml` and `vars/vault.yml`.
