# Lab 05 — Plays and tasks (complete anatomy of a play)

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

🔗 [**Ansible plays and tasks: complete anatomy, execution order, keywords**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/playbooks/plays-et-tasks/) (in French)

In lab 04, you wrote a simple play with just `tasks:`. A play can have
**4 task sections**, which Ansible always runs in the same order, wherever they
sit in the file. Notified handlers run at **three points** of that order:

```text
gather_facts → pre_tasks → handlers → roles → tasks → handlers → post_tasks → handlers
```

Each section has its role:

- **`pre_tasks`**: preparations (snapshot, drain a load balancer, lay down a start marker).
- **`roles`**: factored and reusable code (seen later).
- **`tasks`**: the heart of the deployment.
- **`post_tasks`**: post-deployment checks (smoke test, end marker, notification).
- **`handlers`**: **reactive** tasks, triggered only if another task does `notify:` (lab 06).

> The **parallelism** keywords (`serial:`, `strategy:`, `max_fail_percentage:`) are **not** covered here, they are the subject of [lab 09: parallelism and strategies](../parallelisme-strategies/). Focus first on the **anatomy of a play**.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Write a structured play with **`pre_tasks` + `tasks` + `post_tasks` + `handlers`**.
2. Check the real **execution order** via timestamped marker files.
3. Distinguish a handler from a normal task.
4. Understand how `notify:` triggers a handler, and why an `ok` handler does not run.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible webservers -m ansible.builtin.ping
ansible webservers -b -m ansible.builtin.shell -a "rm -f /tmp/predeploy-* /tmp/postdeploy-*"
```

Expected response: 2 `pong`, then cleanup of the markers from a possible previous run.

## ⚙️ Target tree

```text
labs/ecrire-code/plays-et-tasks/
├── README.md           ← this file
├── playbook.yml        ← TO CREATE, your complete play
└── challenge/
    ├── README.md       ← final challenge (already present)
    └── tests/
        └── test_*.py   ← (already present, pytest+testinfra)
```

## 📚 Exercise 1 — `pre_tasks` ("predeploy" marker)

Create `labs/ecrire-code/plays-et-tasks/playbook.yml` with a single section
to start with:

```yaml
---
- name: Deployer nginx avec un play complet
  hosts: webservers
  become: true

  pre_tasks:
    - name: Marqueur predeploy
      ansible.builtin.copy:
        dest: "/tmp/predeploy-{{ inventory_hostname }}.txt"
        content: "predeploy {{ inventory_hostname }}\n"
        mode: "0644"
```

**Run** it from the root of the repository:

```bash
ansible-playbook labs/ecrire-code/plays-et-tasks/playbook.yml
```

🔍 **Observation**: the task returns `changed` on web1 and web2. The content of
the marker is **stable**: what dates it is its modification time (`mtime`),
set by the system when the file is written.

> ⚠️ **The reflex to avoid**: writing
> `content: "predeploy at {{ ansible_date_time.iso8601 }}"`. `ansible_date_time`
> is a fact: it gives the time of **fact gathering**, not the time of the task,
> and `ansible.cfg` caches facts for 2 hours. On top of that, content that
> changes on every run makes `copy:` return `changed` every time.

## 📚 Exercise 2 — `tasks` (install and start nginx)

Add a `tasks:` section under `pre_tasks:`, with this first task:

```yaml
  tasks:
    - name: Installer nginx
      ansible.builtin.dnf:
        name: nginx
        state: present
```

**Your turn**: add two tasks after it.

1. **Start and enable nginx** with `ansible.builtin.systemd_service`:
   `name: nginx`, `state: started`, `enabled: true`.
2. **Open http in firewalld** with `ansible.posix.firewalld`:
   `service: http`, `permanent: true`, `immediate: true`, `state: enabled`.

Run the playbook again, then query nginx on each server:

```bash
ansible webservers -m ansible.builtin.uri -a "url=http://localhost"
```

🔍 **Observation**: the `predeploy` marker returns `ok` this time, because its
content did not change. The nginx response contains `"server": "nginx/1.20.1"`:
nginx announces its version to every visitor.

## 📚 Exercise 3 — A handler to reload nginx

Hiding that version takes one configuration line, then a reload of nginx. The
reload must happen **only if the file changes**. That is the job of a handler.

Add this task at the end of `tasks:`:

```yaml
    - name: Masquer la version de nginx
      ansible.builtin.copy:
        dest: /etc/nginx/conf.d/securite.conf
        content: "server_tokens off;\n"
        mode: "0644"
      notify: Recharger nginx
```

Then add the `handlers:` section at the end of the play:

```yaml
  handlers:
    - name: Recharger nginx
      ansible.builtin.systemd_service:
        name: nginx
        state: reloaded
```

Run the playbook again, then query nginx once more:

```bash
ansible webservers -m ansible.builtin.uri -a "url=http://localhost"
```

🔍 **Observation**:

- The output shows `RUNNING HANDLER [Recharger nginx]` after the last task of
  `tasks:`. The task changed the file, so the handler runs.
- The response now contains `"server": "nginx"`, without a version number.
- `notify:` carries the **name** of the handler: both texts must be identical.

## 📚 Exercise 4 — `post_tasks` (smoke test and marker)

Add a `post_tasks:` section between `tasks:` and `handlers:`, with this test:

```yaml
  post_tasks:
    - name: Smoke test
      ansible.builtin.uri:
        url: http://localhost
        status_code: 200
```

**Your turn**: add after it a task that lays down
`/tmp/postdeploy-{{ inventory_hostname }}.txt`, modelled on the `predeploy`
marker of exercise 1.

Run the playbook again.

🔍 **Observation**: the handler does not run, because `securite.conf` did not
change. The two `post_tasks:` tasks come last. A smoke test (a quick check
that the service answers) belongs here: it runs after the handlers notified by
`tasks:`, so against an nginx that has already been reloaded.

## 📚 Exercise 5 — Check the execution order

Compare the modification time of the two markers on web1:

```bash
ansible web1.lab -m ansible.builtin.command -a "stat -c '%y %n' /tmp/predeploy-web1.lab.txt /tmp/postdeploy-web1.lab.txt"
```

🔍 **Observation**: the `predeploy` marker is older than the `postdeploy`
marker. The proof comes from the modification time, not from the content of
the files, which never changes. That is what the challenge test compares.

**Your turn**: delete both markers on web1 with the `ansible.builtin.file`
module (`state=absent`, with `-b`), run the playbook again and redo the
comparison. The order holds within a single run: `predeploy` stays older.

## 📚 Exercise 6 — Idempotence, and the handler between two sections

Run the playbook again without changing anything.

🔍 **Observation**: `PLAY RECAP` shows `changed=0` on both servers, and no
`RUNNING HANDLER` line appears.

**Your turn**: change `off` to `on` in the `content:` of the
`Masquer la version de nginx` task, run it again, and spot where
`RUNNING HANDLER [Recharger nginx]` appears in the output. Check the nginx
response with the command from exercise 3, then put `off` back and run again.

🔍 **Observation**: the handler runs **after the last task of `tasks:` and
before the smoke test** of `post_tasks:`. With `on`, the version is back in
the response (`nginx/1.20.1`).

## 🔍 Observations to note

- Execution order **guaranteed**: `gather_facts` → `pre_tasks` → handlers → `roles` and `tasks` → handlers → `post_tasks` → handlers.
- Notified **handlers** run at those three points. To run them earlier: `meta: flush_handlers` (lab 06).
- A handler runs **only if the task that notifies it returns `changed`**, never on `ok`.
- The `notify:` of `Masquer la version de nginx` reloads nginx **only if `securite.conf` changes**. Running the playbook again reloads nothing.

## 🤔 Reflection questions

1. What happens if the `Masquer la version de nginx` task fails? Is the handler triggered? Do the `post_tasks` run?

2. You want to reload nginx **in the middle of `tasks:`**, before a task that needs the new configuration. Which Ansible mechanism do you use? (Hint: `meta: flush_handlers`, lab 06.)

3. Why would the smoke test (`uri:` in `post_tasks`) run **before** the handler's reload if you had put it in `tasks:` instead of `post_tasks:`?

## 🚀 Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) reproduces the `pre_tasks` / `tasks` / `post_tasks` / `handlers` pattern on `db1.lab`, with nginx as in this course: what changes is the host, not the software. Validate it with:

```bash
dsoxlab check ecrire-code-plays-et-tasks
```

## 💡 Going further

- **`meta: flush_handlers`**: force the immediate triggering of pending handlers, without waiting for the end of the section. See [lab 06: handlers](../handlers/).
- **Defensive `pre_tasks`**: a `pre_tasks` that calls an internal `/health` endpoint and fails **before** the slightest change, a classic pattern in production.
- **Parallelism and rolling updates**: `serial:`, `strategy:`, `max_fail_percentage:` are introduced in [lab 09](../parallelisme-strategies/).

## 🔍 Linting with `ansible-lint`

Before running the validation, check the quality of your `playbook.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/plays-et-tasks/playbook.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/plays-et-tasks/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/plays-et-tasks/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

Remove what the course laid down on web1 and web2:

```bash
ansible webservers -b -m ansible.builtin.shell -a "rm -f /tmp/predeploy-* /tmp/postdeploy-* /etc/nginx/conf.d/securite.conf"
ansible webservers -b -m ansible.posix.firewalld -a "service=http permanent=true immediate=true state=disabled"
ansible webservers -b -m ansible.builtin.dnf -a "name=nginx state=absent"
```
