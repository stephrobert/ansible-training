# Install Ansible and check your control node

## 🧠 Reminder

🔗 [**Installing Ansible: pipx, mise, dnf, Execution Environment**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/installation-ansible/)

Ansible is installed on a single machine, the one you drive your servers from:
the control node. Here, that is your workstation.

This lab installs nothing. It opens a terminal on your workstation, and you
install Ansible yourself. The commands of this course also work outside the
lab.

The lesson compares five installation methods. This course follows one, the
one used throughout the training: `ansible-core` 2.21.7 installed with `pipx`.
If `ansible --version` already prints `ansible [core 2.21.7]` on your
workstation, go straight to exercise 2.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Install `ansible-core` 2.21.7 with `pipx`.
2. Read `ansible --version`: the version, the configuration file loaded and
   the installation method.
3. Check that the eight Ansible commands are on your `PATH`.
4. Count the available modules with `ansible-doc`.
5. Install the repository's collections from its `requirements.yml`, then
   check them.

## 🔧 Open the lab

Open the lab first. The whole course takes place in the terminal it opens:

```bash
dsoxlab run decouvrir-installation-ansible
```

```text
ℹ Starting lab decouvrir-installation-ansible (runtime: shell)…
✔ Lab decouvrir-installation-ansible ready. You are now in challenge/work/, your
isolated working directory.
```

You are in the lab's `challenge/work` folder. `exit` closes this terminal, and
the same `dsoxlab run` command brings you back.

## 📚 Exercise 1: install Ansible with pipx

**Predict** what `command -v ansible` prints on a workstation without Ansible,
then run it. It prints nothing: `command -v` gives the path of a command it
finds, and stays silent otherwise. Its exit code confirms it:

```bash
command -v ansible
echo $?
```

```text
1
```

`pipx` installs each Python tool in its own environment and puts its commands
in `~/.local/bin`. Install it with your system's package manager. Refresh the
package list first: on a fresh machine, apt does not know `pipx` yet and
answers "Unable to locate package".

```bash
sudo apt update               # Ubuntu 24.04, Debian 13
sudo apt install -y pipx
```

On AlmaLinux 10, it is `sudo dnf install -y pipx`, with the EPEL repository
enabled. For another system, follow the matching tab in the lesson.

Then ask `pipx` to put its folder on your `PATH`:

```bash
pipx ensurepath
```

```text
/home/<you>/.local/bin is already in PATH.

⚠️  All pipx binary directories have been added to PATH. If you are sure you want to proceed,
try again with the '--force' flag.

Otherwise pipx is ready to go! ✨ 🌟 ✨
```

The folder is already there, because `dsoxlab` lives in it too. If `pipx`
tells you instead that it added it, type `exit`, open a new terminal, then run
`dsoxlab run decouvrir-installation-ansible` again.

Now **install** `ansible-core` version 2.21.7. The version goes after the
package name, separated by `==`:

```bash
pipx install ansible-core==2.21.7
```

The end of the output lists the installed commands:

```text
  installed package ansible-core 2.21.7, installed using Python 3.12.3
  These apps are now globally available
    - ansible
    - ansible-config
    - ansible-console
    - ansible-doc
    - ansible-galaxy
    - ansible-inventory
    - ansible-playbook
    - ansible-pull
    - ansible-test
    - ansible-vault
done! ✨ 🌟 ✨
```

**Count them**: `ansible-core` installs ten commands. The lab checks eight,
the ones you will use in the training. `ansible-pull` and `ansible-test` serve
other purposes.

## 📚 Exercise 2: read `ansible --version`

```bash
ansible --version
```

```text
/home/<you>/.local/share/pipx/venvs/ansible-core/lib/python3.12/site-packages/ansible/_internal/_ssh/_ssh_agent.py:18: CryptographyDeprecationWarning: DSA is deprecated and support will be removed in a future release. Use a more modern signature algorithm.
  from cryptography.hazmat.primitives.asymmetric.dsa import (
ansible [core 2.21.7]
  config file = None
  configured module search path = ['/home/<you>/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /home/<you>/.local/share/pipx/venvs/ansible-core/lib/python3.12/site-packages/ansible
  ansible collection location = /home/<you>/.ansible/collections:/usr/share/ansible/collections
  executable location = /home/<you>/.local/bin/ansible
  python version = 3.12.3 (…) (/home/<you>/.local/share/pipx/venvs/ansible-core/bin/python)
  jinja version = 3.1.6
  pyyaml version = 6.0.5 (with libyaml v0.2.6)
```

The first two lines are not a failure. The `CryptographyDeprecationWarning`
comes from the Python library `cryptography`, which announces the end of an
old algorithm that Ansible still loads. It shows up at the start of every
`ansible*` command and blocks nothing. Ansible tracks the fix in issue
[ansible/ansible#88014](https://github.com/ansible/ansible/issues/88014).

Three lines tell you what matters:

| Line | What it tells you |
| --- | --- |
| `ansible [core 2.21.7]` | The engine version, the one used in the training. |
| `config file` | The `ansible.cfg` file loaded. Here `None`: none. |
| `executable location` | The path of the command, hence the installation method: `~/.local/bin/ansible` with `pipx`, `/usr/bin/ansible` with a distribution package. |

Ansible looks for its `ansible.cfg` in this order and takes the first one
found: the `ANSIBLE_CONFIG` variable, then `./ansible.cfg` in the current
folder, then `~/.ansible.cfg`, then `/etc/ansible/ansible.cfg`. The lab
repository has its `ansible.cfg` at its root. In `challenge/work`, none of the
four exists.

**Find** the root of the lab repository. `dsoxlab catalog list` shows it, in
the `Path` column of the "Installed catalogues" table:

```text
┃ Id      ┃ Active ┃ Path                                               ┃
│ ansible │   ✔    │ /home/<you>/.local/share/dsoxlab/catalogs/ansible │
```

If you play the lab from a clone of the repository, the root is that clone's
folder. Move to the root with `cd`, run `ansible --version` again, and
**compare** the `config file` line:

```text
ansible [core 2.21.7]
  config file = /home/<you>/.local/share/dsoxlab/catalogs/ansible/ansible.cfg
```

This is why Ansible is run from the root of a project: its settings are only
read there. Go back to `challenge/work` with `cd -`, which returns to the
previous folder.

## 📚 Exercise 3: the eight commands

`command -v` accepts several names and prints one line per command found:

```bash
command -v ansible ansible-playbook ansible-doc ansible-galaxy ansible-vault ansible-inventory ansible-config ansible-console
```

```text
/home/<you>/.local/bin/ansible
/home/<you>/.local/bin/ansible-playbook
/home/<you>/.local/bin/ansible-doc
/home/<you>/.local/bin/ansible-galaxy
/home/<you>/.local/bin/ansible-vault
/home/<you>/.local/bin/ansible-inventory
/home/<you>/.local/bin/ansible-config
/home/<you>/.local/bin/ansible-console
```

Count eight lines. If one or two are missing, the installation is
incomplete: reinstall with `pipx reinstall ansible-core`. If none is
printed, `~/.local/bin` is missing from the `PATH`: run
`pipx ensurepath`, then open a new terminal.

**Predict** the result of `command -v ansible-lint`, then check with
`echo $?`. Nothing is printed and the exit code is `1`. `ansible-lint`, which
reviews your playbooks in other labs, is a separate tool: `ansible-core` does
not install it. Add it with `pipx install ansible-lint==26.11.1` when you need
it.

## 📚 Exercise 4: how many modules?

A module is the action Ansible runs on a machine: copy a file, install a
package, start a service. `ansible-doc -l` lists them, one per line, and
`wc -l` counts the lines:

```bash
ansible-doc -l | wc -l
```

```text
71
```

Before the number, the `CryptographyDeprecationWarning` shows up again, with a
line `[WARNING]: Collection at '…/_protomatter' does not have a MANIFEST.json
file…`. It is about an internal Ansible collection and has no effect. These
lines are not counted: they go to the error output, and the `|` pipe only
passes the normal output to `wc`.

`ansible-core` alone brings about 70 modules, those of `ansible.builtin`. The
others come from collections, which you install in the next exercise.

## 📚 Exercise 5: the repository's collections

A collection is a package of modules published in a Git repository, with its own
version number. List the ones you have:

```bash
ansible-galaxy collection list
```

```text
[WARNING]: None of the provided paths were usable. Please specify a valid path with --collections-path.
```

None. The lab repository declares its own in the `requirements.yml` file, at
its root. Move to the root and **find** how many it declares: each collection
takes one `- name:` line:

```bash
grep name: requirements.yml
```

```text
  - name: https://github.com/ansible-collections/ansible.posix.git
  - name: https://github.com/ansible-collections/community.general.git
  - name: https://github.com/ansible-collections/ansible.utils.git
  - name: https://github.com/ansible-collections/ansible.netcommon.git
  - name: https://github.com/ansible-collections/community.libvirt.git
  - name: https://github.com/containers/ansible-podman-collections.git
  - name: https://github.com/ansible-collections/community.hashi_vault.git
  - name: https://github.com/passbolt/lab-passbolt-ansible-collection.git
```

Each collection is named by its Git repository, not by its name on Ansible
Galaxy, the public collection sharing site. Open the file: each entry also
carries a `version:`, the exact ID of a commit. The repository therefore always
installs the code the labs were validated with.

Install them all at once. Allow less than a minute to download them:

```bash
ansible-galaxy collection install -r requirements.yml --no-deps
```

`--no-deps` stops `ansible-galaxy` from fetching these collections'
dependencies from Galaxy. The file declares them itself: for example
`ansible.netcommon` needs `ansible.utils`, which is in the list.

Run `ansible-galaxy collection list` again and **count** the table rows:

```text
# /home/<you>/.ansible/collections/ansible_collections
Collection            Version
--------------------- -------
anatomicjc.passbolt   0.0.15
ansible.netcommon     8.5.0
ansible.posix         2.2.2
ansible.utils         6.0.2
community.general     11.4.7
community.hashi_vault 7.1.0
community.libvirt     2.2.0
containers.podman     1.19.2
```

Eight collections declared, eight installed: nothing was added without the
file saying so.

Count the modules again with the command from exercise 4. With `ansible-core`
2.21.7 and these eight collections, the count goes from 71 to 745.

A given collection is checked by passing its name:

```bash
ansible-galaxy collection list ansible.posix
```

```text
# /home/<you>/.ansible/collections/ansible_collections
Collection    Version
------------- -------
ansible.posix 2.2.2
```

**Try** with a name that does not exist, then read `echo $?`. No table is
printed, yet the exit code is still `0`. To know whether a collection is
installed, you have to read the output, not just the exit code. You will need
this in the challenge.

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) has you write
`challenge/solution.sh`, a script that runs these checks again and exits with
code 0 if the workstation is compliant, 1 otherwise. This is the kind of check
you put in a CI job.

Before writing it, run the tests once from the repository root:

```bash
dsoxlab check decouvrir-installation-ansible
```

The result is `0 / 100`: the script does not exist yet. Each failing line
names a point the tests check. Once the script is written and executable, the
same command must print `100 / 100 pts`.

## 🧹 Cleanup

```bash
dsoxlab clean decouvrir-installation-ansible
```

`dsoxlab clean` puts the lab back in its initial state. It removes neither
Ansible nor the collections, on purpose: the next labs use them. To uninstall
Ansible, run `pipx uninstall ansible-core`.

## 💡 Going further

- `ansible-config dump --only-changed`, run at the repository root, lists only
  the settings its `ansible.cfg` changes from the defaults, with the file each
  one comes from.
- `type -a ansible` lists every `ansible` command on your `PATH`. When two
  installations coexist, the first one runs.
