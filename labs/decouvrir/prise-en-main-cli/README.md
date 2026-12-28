# Getting started with the Ansible CLI: the everyday commands

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repository is self-contained. The lab VMs must answer the
> Ansible ping. From the repository root:
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Five `pong` are expected: `localhost` and the four VMs. Otherwise, run at the
> repository root:
>
> ```bash
> mise install
> mise run provision
> ```
>
> `mise run provision` creates the VMs, then prepares the managed nodes.
>
> The details are in the [root README](../../../README.md#installation).

## 🧠 Recap

🔗 [**Getting started with the Ansible CLI: the 8 everyday commands**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/prise-en-main-cli/) (in French)

Ansible is used through eight commands, each with a precise role:

| Command | What it is for |
| --- | --- |
| `ansible` | Run **a single module** on hosts (ad hoc mode) |
| `ansible-playbook` | Run a YAML playbook (covered in the next lab) |
| `ansible-doc` | Read a module's documentation, without Internet |
| `ansible-config` | See the configuration actually applied |
| `ansible-inventory` | See the inventory's groups and variables |
| `ansible-galaxy` | Install and list collections and roles |
| `ansible-vault` | Encrypt a file that holds a secret |
| `ansible-lint` | Report errors and bad practices in a playbook |

This lab has you practise the last seven. The challenge is about
`ansible-vault`.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Run an ad hoc command on the managed nodes.
2. Find a module option with `ansible-doc`.
3. Read the active configuration and the inventory.
4. Check the version of an installed collection.
5. Encrypt and read back a file with a password file.
6. Fix a playbook from an `ansible-lint` message.

## 🔧 Setup

All the commands of exercises 1 to 5 run from the repository root, where
`ansible.cfg` lives:

```bash
cd $ANSIBLE_TRAINING
```

## 📚 Exercise 1: `ansible` in ad hoc mode

Ad hoc mode runs a single module on a group of hosts, without a playbook. `-m`
gives the module, `-a` its arguments. The module is written with its full name,
or FQCN: `ansible.builtin.ping` is the `ping` module of the `ansible.builtin`
collection.

```bash
ansible all -m ansible.builtin.ping
```

```text
localhost | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
control-node.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
web1.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
db1.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
web2.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

The order of the hosts can change from one run to the next: Ansible queries
them in parallel. `ping` is not a network ping. It opens an SSH connection and
runs a small Python program on the host. A `pong` therefore proves the whole
chain works.

The `-b` option (for *become*) runs the module as root, through `sudo`.
**Predict** the account that the `id` command will see on `db1.lab`, run
**without** `-b`:

```bash
ansible db1.lab -m ansible.builtin.command -a id
```

```text
db1.lab | CHANGED | rc=0 >>
uid=0(root) gid=0(root) groups=0(root) context=unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023
```

Root, although you did not ask for `-b`. Keep this surprise in mind: exercise 3
gives you the reason.

## 📚 Exercise 2: `ansible-doc`, the offline documentation

`ansible-doc` shows the documentation shipped with each module. You want to copy
a file to a host and set its permissions. Open the page of the `copy` module:

```bash
ansible-doc ansible.builtin.copy
```

The page opens in the pager. Type `/` followed by a word to search, `n` for the
next match, `q` to quit. **Find** the option that sets the permissions of the
copied file.

It is `mode`. Here is the start of its description:

```text
   mode    The permissions of the destination file or directory.
           For those used to `/usr/bin/chmod' remember that modes are
           actually octal numbers. You must either add a leading zero
           so that Ansible's YAML parser knows it is an octal number
           (like `0644' or `01777') or quote it (like `'644'' or
           `'1777'') so Ansible receives a string and can do its own
           conversion from string into number.
```

Remember the rule: a mode is written with its leading zero or in quotes, for
example `mode: "0644"`. `ansible-lint` will remind you later.

`ansible-doc -s ansible.builtin.copy` gives the list of options as a task to
fill in, and `ansible-doc -l` lists every installed module.

## 📚 Exercise 3: `ansible-config`, the active configuration

When Ansible does something unexpected, a setting is almost always the cause.
This command lists the settings that differ from the default, with the file
that sets them:

```bash
ansible-config dump --only-changed
```

The output goes through the pager: `q` to quit. **Look for** the setting that
explains the root of exercise 1, then the one that points to the inventory.

The paths shown are those of your repository. Here, they are shortened to
`$ANSIBLE_TRAINING`:

```text
ANSIBLE_PIPELINING($ANSIBLE_TRAINING/ansible.cfg) = True
CACHE_PLUGIN($ANSIBLE_TRAINING/ansible.cfg) = jsonfile
CACHE_PLUGIN_CONNECTION($ANSIBLE_TRAINING/ansible.cfg) = ./.ansible_facts
CACHE_PLUGIN_TIMEOUT($ANSIBLE_TRAINING/ansible.cfg) = 7200
CALLBACKS_ENABLED($ANSIBLE_TRAINING/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
CONFIG_FILE() = $ANSIBLE_TRAINING/ansible.cfg
DEFAULT_BECOME($ANSIBLE_TRAINING/ansible.cfg) = True
DEFAULT_BECOME_ASK_PASS($ANSIBLE_TRAINING/ansible.cfg) = False
DEFAULT_BECOME_METHOD($ANSIBLE_TRAINING/ansible.cfg) = sudo
DEFAULT_FORKS($ANSIBLE_TRAINING/ansible.cfg) = 10
DEFAULT_GATHERING($ANSIBLE_TRAINING/ansible.cfg) = smart
DEFAULT_HOST_LIST($ANSIBLE_TRAINING/ansible.cfg) = ['$ANSIBLE_TRAINING/inventory/hosts.yml']
DEFAULT_PRIVATE_KEY_FILE($ANSIBLE_TRAINING/ansible.cfg) = $ANSIBLE_TRAINING/ssh/id_ed25519
DEFAULT_REMOTE_USER($ANSIBLE_TRAINING/ansible.cfg) = ansible
DEFAULT_STDOUT_CALLBACK($ANSIBLE_TRAINING/ansible.cfg) = ansible.builtin.default
HOST_KEY_CHECKING($ANSIBLE_TRAINING/ansible.cfg) = False
INTERPRETER_PYTHON($ANSIBLE_TRAINING/ansible.cfg) = auto
RETRY_FILES_ENABLED($ANSIBLE_TRAINING/ansible.cfg) = False

GALAXY_SERVERS:
```

`DEFAULT_BECOME = True`: the repository's `ansible.cfg` turns `become` on for
every command. That is why `id` answered root without `-b`. The inventory comes
from `DEFAULT_HOST_LIST`, and the login account from `DEFAULT_REMOTE_USER`:
Ansible connects as `ansible`, then becomes root through `sudo`.

## 📚 Exercise 4: `ansible-inventory`, groups and variables

```bash
ansible-inventory --graph
```

**Predict** which groups `db1.lab` belongs to, then check:

```text
@all:
  |--@ungrouped:
  |--@local:
  |  |--localhost
  |--@control:
  |  |--control-node.lab
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
  |--@rhce_lab:
  |  |--@webservers:
  |  |  |--web1.lab
  |  |  |--web2.lab
  |  |--@dbservers:
  |  |  |--db1.lab
```

`db1.lab` is in `dbservers`, and therefore also in `rhce_lab`, which contains
that group. A group can contain other groups.

Now display all the variables of `web1.lab` with the `--host` option of the
same command. **Find** the login account:

```text
{
    "ansible_python_interpreter": "/usr/bin/python3.9",
    "ansible_ssh_common_args": "-F {{ lookup('env', 'HOME') }}/.cache/dsoxlab/ansible-training/ssh_config -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null",
    "ansible_ssh_private_key_file": "{{ inventory_dir }}/../ssh/id_ed25519",
    "ansible_user": "ansible",
    "lab_domain": "lab",
    "lab_keymap": "fr-oss",
    "lab_locale": "fr_FR.UTF-8",
    "lab_network_cidr": "10.10.20.0/24",
    "lab_network_dns": [
        "10.10.20.1",
        "1.1.1.1"
    ],
    "lab_network_gateway": "10.10.20.1",
    "lab_os_distribution": "AlmaLinux",
    "lab_os_family": "RedHat",
    "lab_os_major_version": "9",
    "lab_timezone": "Europe/Paris"
}
```

`ansible_user` is `ansible`, like `DEFAULT_REMOTE_USER` in the configuration.

## 📚 Exercise 5: `ansible-galaxy`, the installed collections

The repository's `requirements.yml` pins version 11.4.7 of the
`community.general` collection. **Check** the installed version:

```bash
ansible-galaxy collection list community.general
```

The output starts with a `#` line: the directory where the collection is
installed. A table follows:

```text
Collection        Version
----------------- -------
community.general 11.4.7
```

If the collection is missing, or another version shows up, the command
`ansible-galaxy collection install -r requirements.yml --no-deps`, run from the
repository root, installs exactly what the repository asks for.

## 📚 Exercise 6: encrypt with a password file

A secret is never committed in clear text. `ansible-vault` encrypts a file with
AES-256. In automation, the password is not typed on the keyboard: it lives in a
file, passed with the `--vault-password-file` option.

Exercises 6 to 9 take place in a scratch directory of the lab, `essai/`. Git
ignores it, and mise serves the same Ansible versions there as at the
repository root. Outside the repository, mise no longer applies: you would get
another version, or none. From the repository root:

```bash
cd labs/decouvrir/prise-en-main-cli
mkdir -p essai
cd essai
echo "mot-de-passe-essai" > pass-essai
chmod 600 pass-essai
ls -l pass-essai
```

With `-p`, `mkdir` says nothing if the directory already exists, for example
when you resume the course. The line shown by `ls` starts with `-rw-------`:
only you can read and write this file. Ansible does not check these
permissions. Setting them is up to you, so that other accounts on the machine
cannot read the password.

With your editor, create `identifiants.yml`:

```yaml
smtp_user: alertes
smtp_password: s3cret-smtp
```

Encrypt it:

```bash
ansible-vault encrypt --vault-password-file pass-essai identifiants.yml
```

```text
Encryption successful
```

**Predict** the first line of the file, then check with
`head -1 identifiants.yml`:

```text
$ANSIBLE_VAULT;1.1;AES256
```

`1.1` is the format version, `AES256` the algorithm. With a label (`--vault-id`
option), the header becomes `$ANSIBLE_VAULT;1.2;AES256;` followed by the label.
The rest of the file is encrypted.

## 📚 Exercise 7: read back without decrypting on disk

`ansible-vault --help` lists the subcommands: `create`, `decrypt`, `edit`,
`view`, `encrypt`, `encrypt_string` and `rekey`, each with a line of
explanation. **Find** the one that prints the clear content without rewriting
the file, then run it with the same `--vault-password-file`.

It is `view`:

```bash
ansible-vault view --vault-password-file pass-essai identifiants.yml
```

```text
smtp_user: alertes
smtp_password: s3cret-smtp
```

Run `head -1 identifiants.yml` again: the first line is still
`$ANSIBLE_VAULT;1.1;AES256`. `view` wrote nothing. `decrypt`, on the other hand,
puts the file back in clear text on disk.

## 📚 Exercise 8: two failures to read

**First failure.** Run the encryption command of exercise 6 on
`identifiants.yml` again. **Predict** what will happen:

```text
[ERROR]: input is already encrypted
```

`ansible-vault` refuses to encrypt the same file twice. The exit code is 1, and
the file has not changed.

**Second failure.** Make the password file executable, then read the secret
back:

```bash
chmod 755 pass-essai
ansible-vault view --vault-password-file pass-essai identifiants.yml
```

```text
[WARNING]: Error in vault password file loading (default): Problem running vault password script $ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai ([Errno 8] Exec format error: '$ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai'). If this is not a script, remove the executable bit from the file.
[ERROR]: Problem running vault password script $ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai ([Errno 8] Exec format error: '$ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai'). If this is not a script, remove the executable bit from the file.
```

The full path of your repository appears in place of `$ANSIBLE_TRAINING`.

An executable password file is run as a program, which must print the password.
This is meant for fetching it from a secrets store. Yours is not a program.
**Fix** the permissions as the message asks, and check that `view` shows the
content again.

## 📚 Exercise 9: `ansible-lint` on a small playbook

`ansible-lint` is a separate tool: `ansible-core` does not install it. Check
that it is there with `command -v ansible-lint`. If nothing is printed, for
example because you installed Ansible with pipx only, install the version the
repository pins:

```bash
pipx install ansible-lint==26.11.1
```

Stay in `essai/`. With your editor, create `ping.yml`:

```yaml
---
- name: Vérifier la connexion
  hosts: all
  tasks:
    - name: Répondre au ping
      ping:
```

Run the tool:

```bash
ansible-lint ping.yml
```

`CryptographyDeprecationWarning` lines may appear before the verdict. They
come from a Python library and do not change the result.

```text
INFO     Identified $ANSIBLE_TRAINING as project root due config file $ANSIBLE_TRAINING/.ansible-lint.
...
INFO     Executing syntax check on playbook ping.yml (0.41s)
WARNING  Listing 1 violation(s) that are fatal
fqcn[action-core]: Use FQCN for builtin module actions (ping).
ping.yml:6:7 Use `ansible.builtin.ping` or `ansible.legacy.ping` instead.

Read documentation for instructions on how to ignore specific rule violations.

# Rule Violation Summary

  1 fqcn profile:production tags:formatting

Failed: 1 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, but 'shared' profile passed. Rating: 4/5 star
```

The `INFO` lines, six of which are replaced here by `...`, say where
`ansible-lint` found its configuration: the `.ansible-lint` file at the
repository root. That file requires the `production` profile, the strictest.
Two of these lines also show that `ansible-lint` first installs the roles and
collections of `requirements.yml`: the first run needs the network.

The message gives the rule (`fqcn[action-core]`), the line and column (`6:7`),
and the fix. **Fix** `ping.yml`, then run the tool again until you get, after
the same `INFO` lines:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

## 🧹 Cleanup

Go back to the repository root and delete the scratch directory:

```bash
cd $ANSIBLE_TRAINING
rm -r labs/decouvrir/prise-en-main-cli/essai
```

Nothing was changed on the VMs: exercises 1 to 5 only read.

## 🔍 Things to note

- `ansible` runs a module, `ansible-playbook` a playbook. They are two different
  commands.
- `ansible-doc` reads the documentation shipped with the installed modules. It
  therefore always matches your version.
- The repository's `ansible.cfg` changes the behaviour of every command.
  Inside the repository, mise points `ANSIBLE_CONFIG` at that file: it also
  applies from a subdirectory such as `essai/`.
  `ansible-config dump --only-changed` shows it.
- `ansible-vault encrypt` encrypts a whole file. For a single variable in a
  clear-text file, there is `ansible-vault encrypt_string`.

## 🤔 Questions

1. You want to check that the managed nodes answer **and** that `sudo` works.
   Is `-m ansible.builtin.ping` enough?

   No. `ping` proves SSH and Python, not `sudo`. The command
   `ansible all -b -m ansible.builtin.command -a id` must answer `uid=0(root)`
   on the four VMs. `localhost` answers with your own account: the repository
   inventory sets `ansible_become: false` on it, and this host variable wins
   over `-b`.

2. A colleague runs the same ad hoc command as you, from a directory outside
   the repository, and does not get root. What do you have them run first?

   `ansible-config dump --only-changed`, from their directory. Outside the
   repository, mise no longer sets `ANSIBLE_CONFIG`: the command prints
   `CONFIG_FILE() = None`. Without the repository's `ansible.cfg`,
   `DEFAULT_BECOME` keeps its default value, `False`.

3. You want to encrypt a single password in a `vars.yml` that holds ten other
   non-sensitive variables. Is `ansible-vault encrypt` the right tool?

   No: it would encrypt the whole file, which would become unreadable in code
   review. `ansible-vault encrypt_string` encrypts the single value.

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) has you encrypt a
real secret with a password file, as in exercises 6 and 7.

## 💡 Going further

- `ansible-vault rekey` changes the password of an encrypted file without
  touching its content.
- `ansible-navigator` runs playbooks in an execution environment (a container
  image that ships Ansible and its collections).
