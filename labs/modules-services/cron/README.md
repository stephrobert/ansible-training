# Lab: schedule jobs with the `cron` module

> **Standalone lab.** Prerequisite: the 4 lab VMs answer the Ansible ping
> (`ansible all -m ansible.builtin.ping`). If not, run `dsoxlab provision` at
> the root of the repository.

## Reminder

[**Ansible cron module**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-cron/) (in French)

`ansible.builtin.cron` writes a crontab line. The syntax of the five fields
(minute, hour, day, month, day of week) is explained in the Linux
[cron](https://www.stephane-robert.info/docs/admin-serveurs/linux/exploiter/planification/cron/)
lesson (in French).

The module puts the line in one of two places:

- an account's crontab, by default, with `user:` to choose the account;
- a file in `/etc/cron.d/`, with `cron_file:`. Each line there carries the
  account that runs the job.

Above each job, the module writes a `#Ansible: <name>` marker. That marker is
how it finds its line again on the next run.

## Objectives

By the end of this lab, you will know how to:

1. Schedule a job in an account's crontab, and read the line written.
2. Write a complete schedule, without forgetting the minute.
3. Rename a job without leaving a duplicate.
4. Write a file in `/etc/cron.d/`, with a `MAILTO` variable.
5. Suspend, resume and remove a job.

## Preparation

`dsoxlab run modules-services-cron` plays the lab's `setup.yaml` on
**db1.lab**. The course works in the `student` account's crontab and in the
`/etc/cron.d/cours-releve` file. The challenge will be about another file.

The setup stops `crond`, for the challenge. For the course jobs to really run,
give it back with the task seen in the `systemd` lab:

```yaml
---
- name: crond on db1
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: crond started and enabled
      ansible.builtin.systemd_service:
        name: crond
        state: started
        enabled: true
```

Write your playbooks in `labs/modules-services/cron/lab.yml`. This command
reads the crontab of `student`:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "crontab -l -u student"
```

## Exercise 1: a first job

The job writes a line to the system journal, with `logger`:

```yaml
---
- name: Backup
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Back up the notes
      ansible.builtin.cron:
        name: Sauvegarde des notes
        minute: "0"
        hour: "2"
        job: /usr/bin/logger -t notes sauvegarde
        user: student
```

Run it with `--check --diff` first, then for real, twice. Read the crontab
after each run.

<details><summary>Answer</summary>

`--check --diff` shows the two lines that would be added, without writing
anything: the crontab stays empty. The real run writes:

```text
#Ansible: Sauvegarde des notes
0 2 * * * /usr/bin/logger -t notes sauvegarde
```

The second run reports `ok`: the module found its marker again, and the line
below it is already the right one.

</details>

The task carries two `name`s. The task's one is shown on screen. The module's
one is written on the machine: that one is the marker.

## Exercise 2: the hour without the minute

We want to move the backup to 3 am. Remove the `minute: "0"` line and set
`hour: "3"`. Before running, predict the line written.

<details><summary>Answer</summary>

```text
#Ansible: Sauvegarde des notes
* 3 * * * /usr/bin/logger -t notes sauvegarde
```

`minute` defaults to `*`: the job runs every minute between 3:00 and 3:59,
60 times a night.

</details>

Put `minute: "0"` back, keep `hour: "3"`, run, and read the line again.

## Exercise 3: rename a job

Change only the module's `name` to `Sauvegarde nocturne`. Predict how many jobs
the crontab holds after the run, then run twice.

<details><summary>Answer</summary>

Two jobs:

```text
#Ansible: Sauvegarde des notes
0 3 * * * /usr/bin/logger -t notes sauvegarde
#Ansible: Sauvegarde nocturne
0 3 * * * /usr/bin/logger -t notes sauvegarde
```

The module does not know a job was renamed. It looks for
`#Ansible: Sauvegarde nocturne`, does not find it, and adds a job. The old one
keeps running. The second run reports `ok`: the duplicate comes from the name
change, not from the number of runs.

</details>

Add a task that removes the old name:

```yaml
    - name: Remove the old name
      ansible.builtin.cron:
        name: Sauvegarde des notes
        user: student
        state: absent
```

Run, and read the crontab again.

<details><summary>Answer</summary>

Only `Sauvegarde nocturne` is left. `state: absent` removes the marker and the
line below it. To rename a job, always remove the old name.

</details>

## Exercise 4: a file in `/etc/cron.d`

A new playbook, which records the machine's load every ten minutes:

```yaml
---
- name: Load record
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Record the load
      ansible.builtin.cron:
        name: Releve de la charge
        minute: "*/10"
        job: /usr/bin/uptime
        cron_file: cours-releve
```

Run it. Read the error message, and fix the task.

<details><summary>Answer</summary>

`To use cron_file=... parameter you must specify user=... as well`. In
`/etc/cron.d`, each line names the account that runs the job. Add
`user: root`.

</details>

A job's output is mailed to the `MAILTO` address, provided a mail server is
installed. Without one, cron writes it to the journal, on a `CMDOUT` line
(`journalctl -t CROND`). Add a second task, which sets that variable in the
same file:

```yaml
    - name: Message recipient
      ansible.builtin.cron:
        name: MAILTO
        env: true
        value: exploitation@example.com
        cron_file: cours-releve
        user: root
```

Run twice, then read the file and its permissions:

```bash
ansible db1.lab -b -m ansible.builtin.command -a "cat /etc/cron.d/cours-releve"
ansible db1.lab -b -m ansible.builtin.command -a "stat -c '%a %U:%G' /etc/cron.d/cours-releve"
```

<details><summary>Answer</summary>

```text
MAILTO="exploitation@example.com"
#Ansible: Releve de la charge
*/10 * * * * root /usr/bin/uptime
```

With `env: true`, `name` becomes the variable's name. The module puts it at the
top of the file, with no marker above it. The job line carries `root` as its
sixth field. The file is `644`, owned by `root`: the module sets the right
permissions.

Without `env: true`, the same task would write a job named `MAILTO`, which
would run `exploitation@example.com` every minute.

</details>

## Exercise 5: suspend a job

Add `disabled: true` to the load task, run twice, then read the file again.
Then remove `disabled: true`, and run again.

<details><summary>Answer</summary>

With `disabled: true`, the line is commented out, and the marker stays:

```text
#Ansible: Releve de la charge
#*/10 * * * * root /usr/bin/uptime
```

The second run reports `ok`. Without the option, the line comes back as it was.
Keep the schedule and the command in the task that suspends: the module
rewrites the line with what the task holds.

</details>

## Exercise 6: clean up

Write a playbook that removes, in this order:

1. the `MAILTO` variable from the `cours-releve` file;
2. the `Releve de la charge` job from the same file;
3. the `Sauvegarde nocturne` job from the crontab of `student`.

Each task repeats the `name`, the location (`cron_file` and `user`, or `user`
alone) and `state: absent`. For the variable, keep `env: true` too. Predict
what is left in `/etc/cron.d/` after the run, then run twice.

<details><summary>Answer</summary>

```yaml
---
- name: Clean up
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Remove MAILTO
      ansible.builtin.cron:
        name: MAILTO
        env: true
        cron_file: cours-releve
        user: root
        state: absent

    - name: Remove the load record
      ansible.builtin.cron:
        name: Releve de la charge
        cron_file: cours-releve
        user: root
        state: absent

    - name: Remove the backup
      ansible.builtin.cron:
        name: Sauvegarde nocturne
        user: student
        state: absent
```

The `cours-releve` file is gone: the module deletes a file in `/etc/cron.d`
when it removes its last job. Removing the variable last would have left an
empty file. The second run reports `ok`: removing a missing job does nothing.

</details>

## Cleanup

```bash
dsoxlab clean modules-services-cron
```

The cleanup removes the jobs and files of the course and of the challenge,
then gives `crond` back, started and enabled.

## Key takeaways

- The module finds a job by its `#Ansible: <name>` marker. Same name, another
  schedule: the line is updated. Another name: a second job is added.
- To rename a job, remove the old name with `state: absent`.
- `minute` defaults to `*`. An hour without a minute runs the job 60 times.
- In `/etc/cron.d`, `user:` is mandatory: each line names its account.
- `env: true` turns `name` into a variable, put at the top of the file.
- `disabled: true` comments the line out without removing it.

## Reflection questions

1. You wrote by hand, in the crontab of `student`, the line
   `0 3 * * * /usr/bin/logger -t notes sauvegarde`, with no marker. What does
   the exercise 3 playbook do on its next run?
2. Why should a password never go in `job:` or in an `env` variable of a file
   in `/etc/cron.d`?

<details><summary>Answers</summary>

1. It adds its marker above the existing line, and reports `changed`. The
   crontab holds one job only: the module took over the identical line instead
   of writing a second one.
2. The file is `644`: every account on the machine can read it.

</details>

## Final challenge

```bash
dsoxlab challenge modules-services-cron
```

The challenge asks you to write `challenge/solution.yml` from an empty file, on
another file in `/etc/cron.d`. Validation:

```bash
dsoxlab check modules-services-cron
```

## Going further

- `special_time` replaces the five fields: `daily` writes `@daily`, `reboot`
  writes `@reboot`. It does not combine with `minute` or `hour`: the task fails
  with
  `You cannot combine special_time with any of the time or day/date parameters.`
- Without `env: true`, a `name: PATH` task with `value:` writes a job that runs
  the value of `PATH` every minute.

## Lint with `ansible-lint`

```bash
ansible-lint labs/modules-services/cron/lab.yml
ansible-lint --profile production labs/modules-services/cron/challenge/solution.yml
```

If `ansible-lint` answers `Passed: 0 failure(s), 0 warning(s)`, the file
follows the rules of the chosen profile.
