# "It works on my machine"

## The situation

A teammate hands you a playbook that runs fine on their laptop and dies on
yours with a laconic *"couldn't resolve module/action"*. Two hours later the
culprit surfaces: a missing collection. Nobody had ever written down what a
workstation must actually carry before it can be called a control node, so
everyone rediscovers it the hard way. You are going to encode that check once.

Everything happens on **your own control node**, no managed node involved.

Your mission:

1. Refuse anything older than **ansible-core 2.18**.
2. Assert the **8 standard binaries** are on the `PATH`: a control node without
   `ansible-vault` cannot handle a single secret.
3. Assert a real module library is reachable (**at least 100 modules** via
   `ansible-doc`) and that the **3 collections** this repo relies on are
   installed.
4. Make it usable in CI: **exit 0** when the node is fit, **exit 1** with a
   message naming what is missing.

The lab's course practises every command the script needs. The companion
guide explains the installation methods:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/installation-ansible/ (in French)

## 🎯 Challenge — Installation verification script

### ✅ Objective

Write a Bash script `solution.sh` in **this directory**
(`labs/decouvrir/installation-ansible/challenge/solution.sh`), executable, that:

| Step | What the script checks | Command from the course |
| --- | --- | --- |
| 1 | `ansible-core` is version **2.18 or higher** | `ansible --version` |
| 2 | the **8 commands** are on the `PATH`: `ansible`, `ansible-playbook`, `ansible-doc`, `ansible-galaxy`, `ansible-vault`, `ansible-inventory`, `ansible-config`, `ansible-console` | `command -v` |
| 3 | at least **100 modules** are available | `ansible-doc -l` |
| 4 | the **3 collections** `ansible.posix`, `community.general` and `community.libvirt` are installed | `ansible-galaxy collection list` |

The script stops at the first failure, with **exit 1** and a message that names
what is missing. If everything is compliant, it exits with **exit 0**. It
starts with `set -euo pipefail`, so that a failing command does not go
unnoticed.

Two traps seen in the course:

- `command -v` prints nothing for a missing command: its exit code is what
  counts.
- `ansible-galaxy collection list <name>` exits with code 0 even when the
  collection is not installed: you have to read its output.

### 🧪 Validation

`tests/test_functional.py` runs your `solution.sh` on your machine and
expects **exit 0**. It then runs it three more times with a simulated
defect: an `ansible --version` that reports 2.15, an `ansible-doc -l` that
lists only 50 modules, then an `ansible-galaxy collection list` that shows
no collection while still exiting with 0. Each time it expects **exit 1**
and a message naming what is missing. The list of 8 commands is checked by
reading the script:

```bash
dsoxlab check decouvrir-installation-ansible
```

### 🚀 Going further

- Add a **Python version** check (≥ 3.12 expected).
- Display the **detected installation method** (pipx vs dnf vs mise) by
  parsing `ansible --version`.

### 🧹 Reset

To replay the challenge in a clean state:

```bash
dsoxlab clean decouvrir-installation-ansible
```

Your script stays in place: delete `challenge/solution.sh` yourself if you
want to start over.
