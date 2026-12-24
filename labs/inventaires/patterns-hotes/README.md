# Lab 56 — Host patterns (`web*`, `&prod`, `:`, `!`)

> 💡 **Landing directly on this lab without having done the previous ones?**
> Every lab in this repo is **self-contained**. Single prerequisite: the 4 lab
> VMs must respond to the Ansible ping.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```

## 🧠 Recap

🔗 [**Ansible host patterns**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/patterns-hotes/) (in French)

**`--limit`** and the pattern operators let you target **precisely** the hosts you want without touching the playbook. Four essential operators:

| Operator | Effect | Example |
|---|---|---|
| **`:`** | Union (logical OR) | `webservers:dbservers` = web1 + web2 + db1 |
| **`:&`** | Intersection (logical AND) | `webservers:&staging` = web1 (present in both) |
| **`:!`** | Exclusion | `webservers:!web1.lab` = web2 |
| **`*`** | Wildcard | `web*.lab` = web1.lab + web2.lab |

At the RHCE exam, knowing how to target precisely is **essential** so as not to run a dangerous task on the wrong host.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. List the hosts targeted by a pattern with **`--list-hosts`** (without running anything).
2. Combine **union**, **intersection**, **exclusion** in a single pattern.
3. Use **wildcards** (`*`) to match names.
4. Apply **`--limit`** on a playbook to reduce the scope.
5. Understand the **priority order** of the operators.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING/labs/inventaires/patterns-hotes
ansible-inventory -i inventory/hosts.yml --graph
```

The inventory of this lab has **6 groups**: `webservers`, `dbservers`, `prod` (parent), `staging`, `monitoring`, plus the automatic `@ungrouped`. Some hosts belong to **several groups**, and that is what makes the intersections interesting.

## ⚙️ Target tree

```text
labs/inventaires/patterns-hotes/
├── README.md           ← this file
├── inventory/
│   └── hosts.yml       ← inventory with multi-group hosts
└── challenge/
    ├── README.md
    ├── solution.yml    ← the playbook you write for the challenge
    └── tests/
        └── test_functional.py
```

## 📚 Exercise 1 — Discover the inventory

```bash
ansible-inventory -i inventory/hosts.yml --graph
```

Note the multiple membership: **`web1.lab`** is in `webservers`, `prod` (via children), and `staging`. **`db1.lab`** is in `dbservers`, `prod`, and `monitoring`.

🔍 **Observation**: Ansible allows a host to be in **as many groups** as you want. This is what makes the intersections powerful.

## 📚 Exercise 2 — Pattern `all`

```bash
ansible all -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `web2.lab`, `db1.lab`. **`all`** is the implicit root group.

## 📚 Exercise 3 — Union with `:`

```bash
ansible 'webservers:dbservers' -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `web2.lab`, `db1.lab`. The **union** returns all the hosts of the two groups.

🔍 **Observation**: always put the pattern in **single quotes**. Without them, the shell reads `&` as "run in the background", `!` as a history expansion and `*` as a file name wildcard, before Ansible even sees the pattern.

## 📚 Exercise 4 — Intersection with `:&`

```bash
ansible 'webservers:&staging' -i inventory/hosts.yml --list-hosts
```

Output: **`web1.lab`** only. The **intersection** returns the hosts present **in both** groups. `web1.lab` is in `webservers` AND in `staging`. `web2.lab` is in `webservers` but **not** in `staging` → excluded.

🔍 **Observation**: a valuable pattern for **surgical** actions, for example deploying a patch only on the machines that are **both** webservers AND in staging.

## 📚 Exercise 5 — Exclusion with `:!`

```bash
ansible 'webservers:!web1.lab' -i inventory/hosts.yml --list-hosts
```

Output: **`web2.lab`** only. **`!web1.lab`** removes `web1.lab` from the group.

```bash
ansible 'all:!dbservers' -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `web2.lab`. All **except** the dbservers.

## 📚 Exercise 6 — Wildcards

```bash
ansible 'web*.lab' -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `web2.lab`. The **wildcard `*`** matches any sequence of characters.

```bash
ansible '*1.lab' -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `db1.lab`. All the hosts that end with `1.lab`.

## 📚 Exercise 7 — Complex combinations

```bash
ansible 'prod:!monitoring' -i inventory/hosts.yml --list-hosts
```

Output: `web1.lab`, `web2.lab`. All the hosts of prod **except** those in monitoring (db1).

```bash
ansible 'webservers:dbservers:!staging' -i inventory/hosts.yml --list-hosts
```

Output: `web2.lab`, `db1.lab`. Union of webservers and dbservers, **minus** those in staging (web1).

Now write the same terms in another order:

```bash
ansible '!staging:webservers:dbservers' -i inventory/hosts.yml --list-hosts
```

Output: `web2.lab`, `db1.lab`, the same result. Read from left to right, this pattern would remove `staging` from a list that is still empty, then add `webservers` and `dbservers`: `web1.lab` would come back.

🔍 **Observation**: the written order does not matter. Ansible first takes the **union** of all the plain terms, then keeps the hosts of each `:&`, then removes those of each `:!`. For complex patterns, **test with `--list-hosts`** before running the real playbook.

## 📚 Exercise 8 — `--limit` on a playbook

`--limit` applies a pattern **on top of** the target already chosen. Try it on an ad hoc command that targets `all`:

```bash
ansible all -i inventory/hosts.yml --limit 'prod:!monitoring' --list-hosts
```

Output: `web1.lab`, `web2.lab`. The command targets `all`, but `--limit` reduces it to what the pattern keeps. On a playbook that declares `hosts: all`, `--limit` works the same way: that is what the challenge asks for.

## 🔍 Observations to note

- **Idempotence**: a second run of your solution must show `changed=0`
  everywhere in the `PLAY RECAP`. This is the mechanical signal of a playbook
  that follows best practices.
- **Explicit FQCN**: always prefer `ansible.builtin.<module>` (or the
  appropriate collection) over the short name: `ansible-lint --profile
  production` checks it.
- **Targeting convention**: the challenge playbook declares `hosts: all`, and
  the scope goes through `--limit` at run time. The YAML does not change from
  one scope to the next.
- **Isolated reset**: `dsoxlab clean <lab-id>` at the root of the lab cleanly
  uninstalls what the solution set down so you can replay the scenario.

## 🤔 Reflection questions

1. Which command will run a task on **all the servers except `web1.lab` and `db1.lab`**?
2. How do you target **only the hosts present in `prod` AND in `monitoring`**?
3. If you have 50 webservers named `web01` to `web50`, how do you target **only `web10` to `web20`**? (Hint: in a pattern, brackets are not a range; look at `~` and at the position in a group.)

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) asks you to write a playbook that targets `hosts: all` and lays down a marker file. The test runs it with three different `--limit` values and checks that only the expected hosts carry the marker. Automated tests via `pytest+testinfra`:

```bash
pytest -v challenge/tests/
```

## 💡 Going further

- **Brackets in a pattern**: `web[01:05].lab` is not a range. On the lab inventory it only targets `web1.lab`, and `web[1:2].lab` targets `web1.lab` and `web2.lab`: the brackets behave like a list of characters. The `[01:05]` range is only written in the inventory. In a pattern, you target a position in a group: `webservers[0]` gives `web1.lab`, `webservers[0:1]` gives both, end included.
- **Regex**: prefix with `~` (`~web[1-3]\.lab`), rarely used but it exists.
- **`ansible-inventory -i ... --list --limit '...'`**: shows the result of a pattern without running.
- **Processing order**: `:` is an OR, `:&` is an AND, `:!` is an EXCEPT. Ansible processes the `:` first, then the `:&`, then the `:!`, whatever the written order.

## 🔍 Linting with `ansible-lint`

Before running pytest, validate the quality of your `challenge/solution.yml`
with **`ansible-lint`**, from the lab directory:

```bash
ansible-lint challenge/solution.yml
ansible-lint --profile production challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.
