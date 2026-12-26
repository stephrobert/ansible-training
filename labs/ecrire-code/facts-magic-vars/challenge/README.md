# The inventory spreadsheet nobody trusts anymore

## The situation

The capacity report is a spreadsheet, filled in by hand, and it has been wrong
for months: db1's memory figure predates its last resize, and web1's IP was
indeed updated during the network change, in one of the two tabs. Meanwhile,
the machines know all of this about themselves, and Ansible collects it at the
start of every run before throwing it away. From **control-node.lab**, you
build a summary that reads the machines instead of the spreadsheet.

Your mission:

1. On `db1.lab`, write `/tmp/facts-summary.txt` with its inventory name, its
   distribution and its total memory, **read from the facts** and not typed by
   hand.
2. Add the number of hosts the `webservers` group really contains, taken from
   the inventory itself and not from memory.
3. Add **web1.lab's IP address** through `hostvars`, from a play that runs on
   db1.
4. Make sure web1's facts exist before reading them: `hostvars` only carries
   what has already been collected. The play that collects web1 limits its
   collection to the `network` subset with `gather_subset`.

The lab course has you practise every expression you need. The companion
guide explains them:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/facts-magic-vars/

## 🎯 Challenge: a facts summary through `hostvars`

### ✅ Goal

Write `challenge/solution.yml`, a playbook with **two plays**:

1. a first play on **web1.lab**, with no task, that collects its facts and
   limits itself to the `network` subset;
2. a second play on **db1.lab** that writes `/tmp/facts-summary.txt`.

The file holds exactly these five lines, in this order:

```text
db1_hostname=db1.lab
db1_os=AlmaLinux
db1_memory=<integer>
webservers_count=2
web1_ip=<web1's real IPv4, read from its facts>
```

No value is hard-coded: each one comes from a fact, a magic variable or
`hostvars`.

### 🧩 Stuck?

```bash
dsoxlab hint ecrire-code-facts-magic-vars
```

Hints are progressive and **cost points**: the first one points the way, the
last one unblocks you.

### 🚀 Run

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/facts-summary.txt"
```

Check that the five lines are there, with the right values.

> 💡 **Pitfalls**:
>
> - **The repository's fact cache.** `ansible.cfg` keeps facts for 2 hours. A
>   playbook without the play that collects web1 can therefore work on your
>   machine, with the facts of an earlier run, and fail elsewhere. Replay with
>   `--flush-cache` to start from an empty cache.
> - **`gather_facts: false`** on the db1 play: its facts no longer exist,
>   except those the cache may have kept.
> - **The old syntax** `ansible_distribution` still works, but prints a
>   deprecation warning. Write `ansible_facts['...']`.

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-facts-magic-vars
```

The tests read `/tmp/facts-summary.txt` back on db1.lab and compare web1's
address with the machine's. They also replay your playbook with an empty fact
cache: it must succeed, and the facts collected for web1 must carry the
address without carrying the memory. Finally, the second run must change
nothing.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-facts-magic-vars
```

### 💡 Going further

- **What the cache does**: comment out the first play, then run the playbook
  twice, without options and then with `--flush-cache`. Note what changes,
  then put the first play back.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/facts-magic-vars/challenge/solution.yml
   ```
