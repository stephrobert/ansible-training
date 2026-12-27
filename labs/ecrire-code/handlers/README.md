# Handlers: reload a service only when its configuration changes

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository stands alone. The lab VMs must answer the
> Ansible ping. From the root of the repository:
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Five `pong` are expected: `localhost` and the four VMs. Otherwise, run at the
> root of the repository:
>
> ```bash
> mise install
> mise run provision
> ```
>
> Details are in the [root README](../../../README.md#installation).

## 🧠 Reminder

🔗 [**Ansible handlers: notify, listen, flush_handlers and restart-on-config-change**](https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/playbooks/handlers/)

A **handler** is a task that runs only if another task **notified** it and
that task reported `changed`. It reloads or restarts a service only when its
configuration changed.

| Keyword | Where | Role |
| --- | --- | --- |
| **`notify:`** | on a task | names the handler or handlers to notify |
| **`handlers:`** | play section, next to `tasks:` | declares the handlers |
| **`listen:`** | on a handler | makes it listen to a name shared by several handlers |
| **`meta: flush_handlers`** | special task | runs the pending handlers right away |

A `state: restarted` task restarts the service on every run. A handler does
it only when something changed.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **See** that a changed configuration file is not read by a service
   already running.
2. **Write** a handler notified by a task, and check that it does not run
   again when nothing changes.
3. **Notify** several handlers, directly or with `listen:`.
4. **Run** the handlers before a task that depends on them, with
   `meta: flush_handlers`.
5. **Diagnose** a lost notification when a task fails after it.
6. **Have** a wrong line refused with `validate:`.

## 🔧 Preparation

The exercises target the two servers of the `webservers` group, **web1.lab**
and **web2.lab**. They install nginx there and add headers to its
configuration. The Cleanup section removes these headers. Go to the root of
the repository, check that the machines answer, then create the working
folder of the course:

```bash
cd $ANSIBLE_TRAINING
ansible webservers -m ansible.builtin.ping
mkdir -p labs/ecrire-code/handlers/essai
```

All the files of the exercises go in `labs/ecrire-code/handlers/essai/`. Git
ignores this folder.

## 📚 Exercise 1: a written configuration is not a loaded configuration

Create `essai/playbook.yml`. The play targets `webservers`, with
`become: true` and a variable `salle: projection` in `vars:`. Write four
tasks:

1. **Installer nginx**: `ansible.builtin.dnf`, `name: nginx`,
   `state: present`;
2. **Demarrer nginx**: `ansible.builtin.systemd_service`, `name: nginx`,
   `state: started`, `enabled: true`;
3. **Ouvrir http**: `ansible.posix.firewalld`, `service: http`,
   `permanent: true`, `immediate: true`, `state: enabled`;
4. **Annoncer la salle**: `ansible.builtin.lineinfile` with:
   - `path: /etc/nginx/nginx.conf`
   - `regexp: '^\s*add_header\s+X-Cinema\s+'`
   - `line: '    add_header X-Cinema "{{ salle }}";'`
   - `insertafter: '^http\s*\{'`, so that the line lands in the `http`
     block.

Run the playbook, then read the file and the headers served by web1:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml
ansible webservers -b -a "grep -n X-Cinema /etc/nginx/nginx.conf"
curl -sI http://web1.lab/
```

**Before reading the `curl` answer**, say whether the `X-Cinema` header will
be there.

<details><summary>What you should read</summary>

The line is in the file on both servers:

```text
web1.lab | CHANGED | rc=0 >>
18:    add_header X-Cinema "projection";
```

But the nginx answer does not carry the header:

```text
HTTP/1.1 200 OK
Server: nginx/1.20.1
...
```

nginx reads its configuration when it starts or when asked to reload it.
Here, it was already running when the line was written. The version number
in `Server:` depends on the package installed on your server.

</details>

## 📚 Exercise 2: a handler reloads nginx

**Your turn**: add `notify: Relire nginx` to the **Annoncer la salle** task.
Then add a `handlers:` section to the play, at the same level as `tasks:`,
with a handler named `Relire nginx`. It uses
`ansible.builtin.systemd_service` with `name: nginx` and `state: reloaded`.

The name written in `notify:` must be exactly the handler's name, case and
spaces included.

Run with another value for the room, then read the headers again:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=accueil
curl -sI http://web1.lab/
```

<details><summary>What you should read</summary>

```text
TASK [Annoncer la salle] *******************************************************
changed: [web1.lab]
changed: [web2.lab]

RUNNING HANDLER [Relire nginx] *************************************************
changed: [web1.lab]
changed: [web2.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=5    changed=2    unreachable=0    failed=0  ...
```

`curl` now shows `X-Cinema: accueil`. The handler ran after all the tasks of
the play: that is the default moment.

</details>

## 📚 Exercise 3: nothing changes, nothing runs

**Before running**, predict the recap of a second run with the same value.
Then run:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=accueil
```

<details><summary>What you should read</summary>

```text
web1.lab                   : ok=4    changed=0    unreachable=0    failed=0  ...
```

No `RUNNING HANDLER` line. The line was already right, the task answered
`ok`, so it notified nobody.

</details>

## 📚 Exercise 4: notifying two handlers

`notify:` accepts a list. **Your turn**: have the **Annoncer la salle** task
notify both handlers `Relire nginx` and `Noter le changement`. Write this
second handler:

```yaml
- name: Noter le changement
  ansible.builtin.lineinfile:
    path: /tmp/cours-handlers.txt
    line: "salle {{ salle }} le {{ now() }}"
    create: true
    mode: "0644"
```

`now()` gives the time on the workstation at the moment of the run. Run with
`-e salle=balcon`, then read the log:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=balcon
ansible webservers -a "cat /tmp/cours-handlers.txt"
```

Both handlers run, in the order they are written in `handlers:`, not in the
order of the `notify:` list.

> ⚠️ Do not use `ansible_date_time` to date a log in this repository. Facts
> are cached for two hours (`ansible.cfg`), and the value read can come from
> a much older run. On our machines, a log written at 11:25 read 07:31 UTC.

## 📚 Exercise 5: `listen:`, one name for several handlers

Replace the `notify:` list with a single name, `salle changee`. Add
`listen: salle changee` to both handlers. Run with `-e salle=loge`:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=loge
```

The task no longer names any handler, and both run. A third handler
listening to `salle changee` would run too, without touching the task.

## 📚 Exercise 6: two tasks, a single reload

Go back to `notify: Relire nginx` on **Annoncer la salle**, and keep only the
`Relire nginx` handler. **Your turn**: add an **Annoncer le film** task, a
copy of the previous one, which writes `add_header X-Film "{{ film }}";` and
also notifies `Relire nginx`.

**Before running**, predict how many times the handler will run when both
lines change. Then run:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=mezzanine -e film=metropolis
```

<details><summary>What you should read</summary>

Both tasks are `changed`, and there is only **one**
`RUNNING HANDLER [Relire nginx]` line. A handler notified several times runs
only once.

</details>

## 📚 Exercise 7: reading the answer in the same play

Remove the **Annoncer le film** task. After **Annoncer la salle**, add two
tasks that read the header served by nginx on each server:

```yaml
- name: Lire la salle annoncee
  ansible.builtin.uri:
    url: http://localhost/
  register: reponse

- name: Afficher la salle annoncee
  ansible.builtin.debug:
    msg: "{{ reponse.x_cinema | default('aucun en-tete') }}"
```

`uri` stores each header of the answer in the result, in lowercase, with `_`
instead of `-`: `X-Cinema` becomes `x_cinema`.

Run with `-e salle=sans-flush`. **Before reading the result**, say which
room the `debug` task will show.

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=sans-flush
```

<details><summary>What you should read</summary>

```text
TASK [Afficher la salle annoncee] **********************************************
ok: [web1.lab] => {
    "msg": "mezzanine"
}
```

`debug` shows the **previous** room. The handler only ran after all the
tasks, so after the read.

</details>

Now add, between **Annoncer la salle** and **Lire la salle annoncee**, a
task that runs the pending handlers:

```yaml
- name: Relire maintenant
  ansible.builtin.meta: flush_handlers
```

Run again with `-e salle=avec-flush`. The `RUNNING HANDLER` line comes
before the read, and `debug` shows `avec-flush`.

> 💡 The reload command returns before nginx has finished loading its new
> configuration. A request sent in the following milliseconds can get the
> old answer. On our machines, the new one is served after about 200 ms.

## 📚 Exercise 8: the task that fails after the notification

Remove **Relire maintenant** and the two read tasks. After **Annoncer la
salle**, add a task that writes a programme page:

```yaml
- name: Poser le programme
  ansible.builtin.copy:
    src: programme.txt
    dest: /usr/share/nginx/html/programme.txt
    mode: "0644"
```

Do **not** create `essai/programme.txt` yet. Run with `-e salle=panne`, then
read the headers:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=panne
curl -sI http://web1.lab/
```

The **Poser le programme** task fails (`Could not find or access
'programme.txt'`). No handler runs, and `curl` still shows the old room.

Now create the file, with any text, then run again:

```bash
echo "programme du soir" > labs/ecrire-code/handlers/essai/programme.txt
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=panne
curl -sI http://web1.lab/
```

**Diagnose**: the run is green, the `panne` line is in the file, and yet
`curl` does not show it.

<details><summary>The explanation</summary>

On the first run, **Annoncer la salle** wrote the line and notified the
handler. The play stopped on the next error, and the pending handler never
ran. On the second run, the line was already there: the task answered `ok`
and notified nobody. The notification is lost.

Reload nginx by hand, then check the header:

```bash
ansible webservers -b -m ansible.builtin.systemd_service -a "name=nginx state=reloaded"
curl -sI http://web1.lab/
```

`force_handlers: true`, written at play level **before** the failing run,
runs the handlers already notified despite the error. Added afterwards, it
catches nothing up: the notification was lost with the failed run.

</details>

## 📚 Exercise 9: `validate:` refuses a wrong line

Create `essai/validate.yml`, a play on `webservers` with `become: true`. It
holds the **Annoncer la salle** task, with a wrong line and a check:

```yaml
line: '    add_header X-Cinema;'
validate: /usr/sbin/nginx -t -c %s
```

It notifies the `Relire nginx` handler, which you declare in the same play.
Run, then read the file again:

```bash
ansible-playbook labs/ecrire-code/handlers/essai/validate.yml
ansible webservers -b -a "grep -n X-Cinema /etc/nginx/nginx.conf"
```

<details><summary>What you should read</summary>

```text
[ERROR]: Task failed: Module failed: failed to validate: rc:1 error:nginx: [emerg] invalid number of arguments in "add_header" directive in /root/.ansible/tmp/.../tmpkutuuf7g:19
```

The file in place keeps the line `add_header X-Cinema "panne";`, and the
handler did not run. The path quoted is the one of the temporary file.

</details>

🔍 **Observation**: `nginx -t` checks the syntax. A setting that is accepted
but wrong, a wrong port or a wrong value, still passes the check.

## 🧹 Cleanup

Remove the headers of the course, reload nginx, then remove the files written
and the working folder. nginx stays installed.

```bash
ansible webservers -b -m ansible.builtin.lineinfile -a "path=/etc/nginx/nginx.conf regexp=X-Cinema state=absent"
ansible webservers -b -m ansible.builtin.lineinfile -a "path=/etc/nginx/nginx.conf regexp=X-Film state=absent"
ansible webservers -b -m ansible.builtin.systemd_service -a "name=nginx state=reloaded"
ansible webservers -b -m ansible.builtin.file -a "path=/tmp/cours-handlers.txt state=absent"
ansible webservers -b -m ansible.builtin.file -a "path=/usr/share/nginx/html/programme.txt state=absent"
rm -r labs/ecrire-code/handlers/essai
```

## 🔍 Observations to note

- A handler runs only if a task notifies it **and** reports `changed`.
- By default, handlers run at the end of the task section, once each, in the
  order of `handlers:`.
- `listen:` gives several handlers a shared name.
- `meta: flush_handlers` runs them right away, before a task that depends on
  the new configuration.
- If a task fails after a notification, the handler does not run, and the
  next run does not catch it up. Reload the service by hand.
- `validate:` prevents writing a file with wrong syntax. It does not say
  whether the setting is the right one.

## 🤔 Questions to think about

1. A play changes five nginx configuration files. You want a single reload
   at the end. How many handlers do you declare, and how many tasks notify
   it?

   <details><summary>Answer</summary>

   A single handler, notified by the five tasks. It runs only once.

   </details>

2. Why not a `state: reloaded` task at the end of the play, instead of the
   handler?

   <details><summary>Answer</summary>

   It would reload nginx on every run and report `changed` every time, even
   when nothing changed. The recap would no longer tell whether the
   configuration moved.

   </details>

3. Which two moves avoid sending nginx a broken configuration, then
   believing it is applied?

   <details><summary>Answer</summary>

   `validate:` on the task that writes the file, to refuse wrong syntax.
   Then a read of the real answer, with `uri` after `meta: flush_handlers`,
   to check that the setting is served.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **Handlers of a role**: they live in `roles/<role>/handlers/main.yml` and
  are notified by name from the tasks of the role.
- **`notify:` with a variable**: `notify: "{{ service_handler }}"` lets a
  role choose the handler to notify.

## 🔍 Linting with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/handlers/challenge/solution.yml
```
