# The host that must say who owns it

## The situation

Half the fleet has no owner. When a machine goes wrong at 2 a.m., the on-call
engineer has to guess which team to wake up, and the only answer lives on a
year-old wiki page. The inventory cannot help: it describes what Ansible
manages, not what the machine carries. So the machine will say it itself, and
Ansible will read it back on every run, next to the facts it already gathers.
You start with **db1.lab**, from **control-node.lab**.

Your mission:

1. Drop on db1 a **static INI custom fact** declaring the project it belongs
   to, its version, and the team that owns it.
2. Drop a second fact that is an **executable script returning JSON**: what no
   static file can know, such as the running kernel and the uptime.
3. Set the right modes: a static fact is read, a dynamic fact must be
   **executable**. The wrong mode is the classic failure here, and its error
   message will not help you.
4. Gather facts again, then read both back through **`ansible_local`** and
   write the proof file on db1.

The lab course has you practise each of these steps. The companion guide
explains them:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/custom-facts/

## 🎯 Challenge: two custom facts and a proof file

### ✅ Goal

Write `challenge/solution.yml`, a playbook that targets **db1.lab** and does
everything in **a single play**:

1. Drop `/etc/ansible/facts.d/lab14a.fact`, mode `0644`, with this content:

   ```ini
   [project]
   name = lab14a
   version = 2.3.0

   [team]
   owner = equipe-data
   ```

2. Drop `/etc/ansible/facts.d/lab14a-uptime.fact`, mode `0755`: a Bash script
   that prints a JSON object with two keys, `kernel` (the output of `uname -r`)
   and `uptime_seconds` (an integer, the seconds since boot).
3. Read both facts back with `ansible_local`, then write
   `/tmp/lab14a-custom-facts.txt`, mode `0644`, owner `root`, with four
   lines, in this order:

   ```text
   project: <name from the project section>
   version: <version from the project section>
   owner: <owner from the team section>
   kernel: <kernel returned by the script>
   ```

   For example, for another project on another machine:

   ```text
   project: facturation
   version: 1.0.7
   owner: equipe-web
   kernel: 6.12.0-55.el10.x86_64
   ```

Every line of the proof file is read from `ansible_local`, never hard-coded.

### 🧩 Stuck?

```bash
dsoxlab hint ecrire-code-custom-facts
```

Hints are progressive and **cost points**: the first one points the way, the
last one unblocks you.

### 🚀 Run

```bash
ansible-playbook labs/ecrire-code/custom-facts/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lab14a-custom-facts.txt"
```

> 💡 **Pitfalls**:
>
> - **The repository's fact cache.** On the second run, the custom facts come
>   from the cache, and a playbook that forgets to gather facts again after
>   dropping them seems to work. Test with `dsoxlab clean
>   ecrire-code-custom-facts` then `--flush-cache`.
> - **A badly read file does not fail fact gathering**: Ansible prints a
>   `[WARNING]` and puts an error message in place of the value. The task
>   that reads a key fails afterwards.

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-custom-facts
```

The tests check the modes of both files, then what Ansible reads back with
`setup -a "filter=ansible_local"`: the content of the INI fact, and a `kernel`
equal to db1's kernel with an integer `uptime_seconds`. They compare the proof
file with the four expected lines. Finally, they replay your playbook on a db1
without `/etc/ansible/facts.d` and with an empty fact cache: it must redo
everything on the first try, then change nothing on the second run.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-custom-facts
```

### 💡 Going further

- **Another directory**: the `setup` module accepts `fact_path:` to read
  custom facts somewhere other than `/etc/ansible/facts.d`.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/custom-facts/challenge/solution.yml
   ```
