# Lab 99: RHEL system roles, setting the time with `timesync`

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" expected
> ```
>
> If it fails, run `mise install && dsoxlab provision` at the repo root (see
> [root README](../../../README.md#installation) for the details).

## 🧠 Recap

🔗 [**RHEL system roles**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/rhel-system-roles/) (in French)

A **system role** is a role maintained by the
[linux-system-roles](https://linux-system-roles.github.io/) project, which Red
Hat ships with its distribution. It configures a subsystem (time, firewall,
SELinux, storage…) from variables. You no longer describe the configuration
file, you describe the result you want: the role picks the daemon, installs the
package, generates the file and restarts the service.

The course works on **web2.lab**. The challenge targets **db1.lab**: do not
touch it during the course.

## 📦 Package or collection

The same project ships in two ways:

| | `rhel-system-roles` package | `fedora.linux_system_roles` collection |
| --- | --- | --- |
| Install | `dnf install rhel-system-roles`, AppStream repo | `ansible-galaxy collection install` |
| Location | `/usr/share/ansible/collections/` and `/usr/share/ansible/roles/` | `~/.ansible/collections/` |
| Call name | `redhat.rhel_system_roles.timesync` | `fedora.linux_system_roles.timesync` |
| Support | Red Hat | community |

The package also installs the roles under their legacy names,
`rhel-system-roles.timesync` and `linux-system-roles.timesync`. On AlmaLinux
9.9, it is at version 2.4.2. It pulls `ansible-core` 2.14 from the
distribution: 12 packages in total.

A role is looked up **on the machine that runs `ansible-playbook`**, never on
the target. In this training, that is your workstation, and the package only
installs with `dnf`, on a RHEL-family control node. This lab therefore uses the
collection, installed by the repo's `requirements.yml`. The two are not at the
same version: package 2.4.2 ships `timesync` 1.14.1, collection 1.121.0 ships
`timesync` 1.11.4. The variables used in this course are the same in both; the
package version adds two, `timesync_secure_logging` and
`timesync_remove_keyfile_if_no_keys`.

Check the installed version:

```bash
ansible-galaxy collection list fedora.linux_system_roles
```

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Find a system role and read its interface: the role's `defaults/main.yml`
   and `README.md`.
2. Call a system role by its full name from a play.
3. Configure `chronyd` through variables, without writing `/etc/chrony.conf`.
4. Check the result by querying the daemon, not just the file.
5. Predict what the role does when a variable disappears or a key is misspelt.

## 🔧 Setup

Start the lab. The session opens on your workstation, at the repo root:

```bash
dsoxlab run roles-system-roles
```

Check that web2 answers:

```bash
ansible web2.lab -m ansible.builtin.ping
```

## 📚 Exercise 1: find the role and read its interface

List the roles of the collection:

```bash
ansible-doc -t role -l fedora.linux_system_roles
```

The list has about forty roles, including `firewall`, `selinux`, `storage`,
`sshd` and `timesync`. `ansible-doc -t role fedora.linux_system_roles.timesync`
prints nothing: this role does not describe its arguments in `meta/`. Its
documentation lives in its directory:

```bash
ls ~/.ansible/collections/ansible_collections/fedora/linux_system_roles/roles/timesync/
```

A role's public variables are in `defaults/main.yml`:

```bash
grep -vE '^\s*#|^$' ~/.ansible/collections/ansible_collections/fedora/linux_system_roles/roles/timesync/defaults/main.yml
```

```yaml
timesync_ntp_servers: []
timesync_ptp_domains: []
timesync_dhcp_ntp_servers: false
timesync_step_threshold: -1.0
timesync_min_sources: 1
timesync_ntp_hwts_interfaces: []
timesync_ntp_provider: ""
timesync_max_distance: 0
timesync_transactional_update_reboot_ok:
timesync_ntp_ip_family: ""
```

They all start with `timesync_`. That is what lets you call several system
roles in one play without their variables getting mixed up.

**Your turn**: open the role's `README.md` and find:

1. the key of a `timesync_ntp_servers` entry that writes `pool` instead of
   `server` in `chrony.conf`;
2. the variable that sets the threshold of the `makestep` directive, that is,
   the offset beyond which chrony corrects the clock in one step;
3. the only required key of a `timesync_ntp_servers` entry.

## 📚 Exercise 2: back up and read the starting state

The role will rewrite three files on web2. Back them up in `/root`, to put them
back at the end of the course:

```bash
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/chrony.conf dest=/root/chrony.conf.avant-cours remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/sysconfig/chronyd dest=/root/chronyd.avant-cours remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/etc/sysconfig/network dest=/root/network.avant-cours remote_src=true"
```

Read the active directives of `chrony.conf`, without the comments:

```bash
ansible web2.lab -b -m ansible.builtin.command -a "grep -vE '^#|^$' /etc/chrony.conf"
```

```text
pool 2.almalinux.pool.ntp.org iburst
sourcedir /run/chrony-dhcp
driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
keyfile /etc/chrony.keys
ntsdumpdir /var/lib/chrony
leapsectz right/UTC
logdir /var/log/chrony
```

This is the configuration shipped by AlmaLinux. `sourcedir /run/chrony-dhcp`
lets the DHCP client add its own NTP servers.

## 📚 Exercise 3: call the role

Create `labs/roles/system-roles/cours-heure.yml`. With what you found in
exercise 1, fill in the `???`: a single server, `pool.ntp.org`, declared as a
pool, with `iburst`, and a correction threshold of 0.5 seconds.

```yaml
---
- name: Set the time on web2
  hosts: web2.lab
  become: true
  vars:
    timesync_ntp_servers:
      - ???: pool.ntp.org
        ???: true
        iburst: true
    ???: 0.5
  roles:
    - role: ???
```

For the role, first try the short name, `timesync`, and run:

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

```text
[ERROR]: The role 'timesync' was not found in: …/labs/roles/system-roles/roles:~/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:…
```

**Your turn**: explain why Ansible does not find it, then replace it with the
role's full name in the collection.

## 📚 Exercise 4: predict the file, then run

**Your turn**: before running, write down the two lines the role will produce
for your server and for your threshold. Also say whether `sourcedir` will still
be there. Then run:

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

The end of the output:

```text
RUNNING HANDLER [fedora.linux_system_roles.timesync : Restart chronyd] *********
changed: [web2.lab]

PLAY RECAP *********************************************************************
web2.lab                   : ok=21   changed=4    unreachable=0    failed=0    skipped=30   rescued=0    ignored=0
```

Compare with your prediction:

```bash
ansible web2.lab -b -m ansible.builtin.command -a "grep -vE '^#|^$' /etc/chrony.conf"
```

```text
pool pool.ntp.org iburst
makestep 0.5 3
rtcsync
driftfile /var/lib/chrony/drift
ntsdumpdir /var/lib/chrony
```

The role does not edit the original file: it generates it entirely. Everything
you did not ask for disappears, `sourcedir` included. It also does two things
you did not ask for:

```bash
ansible web2.lab -b -m ansible.builtin.command -a "head -4 /etc/chrony.conf"
ansible web2.lab -b -m ansible.builtin.command -a "grep PEERNTP /etc/sysconfig/network"
```

```text
#
# Ansible managed
#
# system_role:timesync
```

```text
PEERNTP=no
```

The header warns the next administrator that the file is generated.
`PEERNTP=no` stops the network client from injecting the DHCP NTP servers. It
follows from `timesync_dhcp_ntp_servers: false`, the default value.

## 📚 Exercise 5: query the daemon

The file tells what is written. `chronyc` tells what the daemon uses. Run it
right after the playbook:

```bash
ansible web2.lab -m ansible.builtin.command -a "chronyc tracking"
```

```text
Reference ID    : 00000000 ()
Stratum         : 0
…
Leap status     : Not synchronised
```

The handler has just restarted `chronyd`, which has not picked a source yet.
**Your turn**: wait a minute, run the same command again and note what changed
in `Reference ID`, `Stratum` and `Leap status`.

```text
Reference ID    : 2D0D692C (45-13-105-44.cust.milkywan.net)
Stratum         : 3
…
Leap status     : Normal
```

The selected servers change from one try to the next: the pool hands out
several. Look at them:

```bash
ansible web2.lab -m ansible.builtin.command -a "chronyc -N sources"
```

```text
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^- pool.ntp.org                  1   6    17    58   +871us[ +871us] +/-   11ms
^+ pool.ntp.org                  2   6    17    58  +1600us[+1589us] +/-   22ms
^* pool.ntp.org                  2   6    17    58   -956us[ -966us] +/-   11ms
^- pool.ntp.org                  1   6    17    58  -2422us[-2422us] +/-   15ms
```

`-N` shows the name declared in the configuration instead of the address. The
line marked `^*` is the source the clock is locked on. A check run too soon
after the role lands on `Not synchronised`: give the daemon time to choose.

## 📚 Exercise 6: run again, then remove a variable

**Your turn**: run the playbook again without changing anything, and predict
the `changed` value in the recap.

```text
web2.lab                   : ok=20   changed=0    unreachable=0    failed=0    skipped=30   rescued=0    ignored=0
```

Now delete the correction threshold line from `cours-heure.yml`. **Your turn**:
which `makestep` line will the role write? Check without changing anything,
with `--check --diff`:

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml --check --diff
```

```text
--- before: /etc/chrony.conf
+++ after: …/chrony.conf.j2
@@ -7,7 +7,7 @@
 pool pool.ntp.org iburst
 # Allow the system clock to be stepped in the first three updates.
-makestep 0.5 3
+makestep 1.0 3
 # Enable kernel synchronization of the real-time clock (RTC).
 rtcsync
```

Without the variable, the role goes back to its default value. It keeps nothing
from the previous run, unlike a `lineinfile`. In `--check` mode, the recap
reports changes, but the file is not modified. Then run the playbook for real,
and check:

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
ansible web2.lab -b -m ansible.builtin.command -a "grep makestep /etc/chrony.conf"
```

```text
makestep 1.0 3
```

## 📚 Exercise 7: a misspelt key

In `cours-heure.yml`, replace your server's `hostname` key with `name`.
**Your turn**: will the role reject the variable right away, or go on until a
specific task? Run:

```bash
ansible-playbook labs/roles/system-roles/cours-heure.yml
```

```text
TASK [fedora.linux_system_roles.timesync : Generate chrony.conf file] **********
[ERROR]: Task failed: object of type 'dict' has no attribute 'hostname'
…
web2.lab                   : ok=16   changed=0    unreachable=0    failed=1    skipped=13   rescued=0    ignored=0
```

The role does not check its variables up front. It installs what it needs, then
fails while generating the file, without having modified it. The message names
the missing key. Put `hostname` back.

## 🧹 Clean up

Put back the three original files of web2, remove the backups, and restart
`chronyd` on the old configuration. The role also leaves timestamped copies,
ending in `~`, next to each file it replaces: remove them.

```bash
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/chrony.conf.avant-cours dest=/etc/chrony.conf remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/chronyd.avant-cours dest=/etc/sysconfig/chronyd remote_src=true"
ansible web2.lab -b -m ansible.builtin.copy -a "src=/root/network.avant-cours dest=/etc/sysconfig/network remote_src=true"
ansible web2.lab -b -m ansible.builtin.shell -a "rm -f /root/*.avant-cours /etc/chrony.conf.*~ /etc/sysconfig/*~"
ansible web2.lab -b -m ansible.builtin.systemd_service -a "name=chronyd state=restarted"
rm labs/roles/system-roles/cours-heure.yml
git status --short
```

`git status --short` must print nothing.

## 🔍 Key takeaways

- A system role is called by its full name: the collection, then the role.
- Its interface is in `defaults/main.yml` and its `README.md`. A variable that
  is not there is not meant for you.
- The role generates the whole file. A removed variable goes back to its
  default value on the next run.
- `chronyc` tells what the daemon uses. Right after a restart, give it time to
  pick a source before drawing conclusions.

## 🤔 Reflection questions

1. You set `timesync_ntp_provider: ntp` on a machine where only `chrony` is
   installed. What does the role do? Look for the answer in `tasks/main.yml`,
   at the `Install ntp` task.
2. Which variable would bring `sourcedir` back into `chrony.conf`, and what
   would happen to `PEERNTP`?
3. On an AlmaLinux control node, after `dnf install rhel-system-roles`, what
   name would you give the role in `roles:`? Why does Ansible find it without
   any configuration?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **The other roles of the collection**: `firewall`, `selinux`, `storage`,
  `sshd`. They follow the same logic: variables prefixed with the role name,
  `defaults/main.yml` as the interface, files generated entirely.
- **`timesync_dhcp_ntp_servers: true`**: run the play again with this variable
  and look at what happens to `sourcedir` and `PEERNTP`.
