# An identifier nobody should have to type

## The situation

The support tool correlates incidents by a system identifier: short hostname,
then running kernel. Today someone builds that string by hand and pastes it
into the ticket, and gets it wrong roughly one time in five, usually right
after a kernel update, when the machine no longer runs what the ticket claims.
The host knows both halves perfectly well. You only have to ask it, assemble
the answer, and write it down. You do it on **db1.lab**, without gathering its
facts.

Your mission:

1. Capture the **short hostname** and the **running kernel** with two read-only
   commands, keeping each result.
2. Make sure those reads never report `changed`: a command that only looks at
   the system changes nothing, and must say so, or your playbook is never
   idempotent again.
3. Assemble the two captured values into a single **runtime fact**.
4. Write it on db1 as `system_id=<hostname>:<kernel>`.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/register-set-fact/ (in French)

## 🎯 Challenge: `register` then `set_fact` to compute an identifier

### ✅ Goal

Write `challenge/solution.yml` which, on **db1.lab** and without gathering
facts:

1. Fetches 2 pieces of system information with `ansible.builtin.command` and
   `register`.
2. Combines them into a **runtime fact** with `set_fact`.
3. Writes the result to `/tmp/system-id.txt`, on one line:
   `system_id=<hostname>:<kernel>`.

### Skeleton

```yaml
---
- name: Challenge - register puis set_fact
  hosts: db1.lab
  become: true
  gather_facts: false

  tasks:
    - name: Récupérer le hostname court
      ansible.builtin.command: ???      # command that prints the short name
      register: ???
      changed_when: ???                 # read-only, so never changed

    - name: Récupérer la version du noyau
      ansible.builtin.command: ???      # command that prints the kernel
      register: ???
      changed_when: ???

    - name: Construire system_id
      ansible.builtin.set_fact:
        system_id: ???

    - name: Poser /tmp/system-id.txt
      ansible.builtin.copy:
        dest: /tmp/system-id.txt
        content: "system_id={{ system_id }}\n"
        mode: "0644"
```

The `system_id` fact holds the short name, a colon, then the kernel:
`db1:5.14.0-…el9_….x86_64`. The `system_id=` prefix comes from the
`copy` task, not from the fact.

#### Command hints

- Short name: the command `hostname -s` prints `db1`, without the `.lab`
  domain.
- Kernel: the command `uname -r` prints something like
  `5.14.0-…el9_….x86_64`.

### 🚀 Run

```bash
ansible-playbook labs/ecrire-code/register-set-fact/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/system-id.txt"
```

> 💡 **Pitfalls**:
>
> - **The repository's fact cache** keeps facts for 2 hours. A playbook that
>   reads `ansible_facts` without gathering them can work for you thanks to an
>   earlier run, then fail on a fresh machine. Take both values from the
>   commands you register.
> - **A read-only command** reports `changed` on every run until you tell it
>   otherwise.

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-register-set-fact
```

The tests check on db1:

- `/tmp/system-id.txt` exists;
- it contains exactly `system_id=<hostname -s>:<uname -r>`, values read on db1
  when the test runs;
- your playbook still succeeds on a db1 without that file and with an empty
  fact cache, and it gathers no facts from db1;
- a second run changes nothing.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-register-set-fact
```

### 💡 Going further

- **Compare with facts**: `ansible_facts['hostname']` and
  `ansible_facts['kernel']` give the same values after a gathering. Which of
  the two approaches costs less on 200 machines?
- **Several hosts**: `set_fact` is per machine. Target `webservers` and write
  one file per host.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/register-set-fact/challenge/solution.yml
   ```
