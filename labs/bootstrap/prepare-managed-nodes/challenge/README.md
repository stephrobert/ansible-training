# Three nodes to put back on their feet

On **web1.lab**, **web2.lab** and **db1.lab**, someone stopped chronyd and
firewalld, and the line that names the control node is gone from `/etc/hosts`.
Clocks will drift, nothing is filtered any more, and scripts that call
`control-node.lab` by name depend on the DNS of the lab network. You write the
playbook that brings these three nodes back to a known state, and that can be
replayed without breaking anything.

## 🎯 What is expected

From your workstation, in the training repository, write
`labs/bootstrap/prepare-managed-nodes/challenge/solution.yml`. It targets the
`rhce_lab` group of the repository inventory (web1, web2 and db1).

| Item | Expected state on each managed node |
| --- | --- |
| chronyd | started, and enabled at boot |
| firewalld | started, and enabled at boot |
| SSH in firewalld | allowed right away **and** after a reload or a reboot |
| `/etc/hosts` | **a single** line for `control-node.lab`, with its real address |
| Second run | `changed=0` on the three nodes |

The real address of control-node.lab is in its facts:

```bash
ansible control-node.lab -m ansible.builtin.setup -a "filter=ansible_default_ipv4"
```

Run your playbook from the root of the repository:

```bash
ansible-playbook labs/bootstrap/prepare-managed-nodes/challenge/solution.yml
```

Your playbook runs without `-e`: `dsoxlab check` replays it as is. Write
the address in the task, or read it from the facts of control-node.lab as
the lesson does.

SELinux is already in enforcing mode in the image, and the course checks it
with you. The challenge does not grade it.

The full bootstrap, the one `mise run provision` runs, is at the root of the
repository: `bootstrap/prepare-managed-nodes.yml`. It does more than this
challenge (packages, SELinux, timezone, every node in `/etc/hosts`). Read it
once you have written yours.

## 🧩 Stuck?

```bash
dsoxlab hint bootstrap-prepare-managed-nodes
```

## ✅ Check

```bash
dsoxlab check bootstrap-prepare-managed-nodes
```

The tests check, on web1, web2 and db1:

- chronyd started and enabled;
- firewalld started and enabled, and SSH allowed in the running configuration
  as well as in the permanent one (a single test for the three);
- a single `/etc/hosts` line for `control-node.lab`, with the address the
  machine really carries;
- a second run of your playbook at `changed=0`.

## 🧹 Reset

```bash
dsoxlab clean bootstrap-prepare-managed-nodes
```

The cleanup puts chronyd, firewalld and the `control-node.lab` line back on the
three nodes, and removes what the course exercises left on control-node.lab.
