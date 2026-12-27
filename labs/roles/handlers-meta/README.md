# Lab 60: roles, `handlers/` and `meta/`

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

🔗 [**Ansible roles: handlers and meta**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/handlers-meta/) (in French)

The lesson sets the rule: the configuration changes, `reloaded`; the binary
changes, `restarted`. It also shows that a handler only runs when a task that
names it reports `changed`. This course has you observe these rules on a real
role, then reproduce two cases the lesson describes:

- a handler that succeeds while the service did not take the new
  configuration;
- a timestamped trace that fakes a change on every run.

The lab ships a complete role, `roles/webserver`, and a `playbook.yml` that
applies it to **web1.lab**. The course works on web1. The challenge is about
**db1.lab**: leave it alone during the course.

## 🔧 Setup

Start the lab. The session opens on your workstation, at the root of the
repository:

```bash
dsoxlab run roles-handlers-meta
```

Check that web1 answers:

```bash
ansible web1.lab -m ansible.builtin.ping
```

## 📚 Exercise 1: who notifies what

Find the role's `notify:` lines:

```bash
grep -n -B6 'notify' labs/roles/handlers-meta/roles/webserver/tasks/main.yml
```

Then open `labs/roles/handlers-meta/roles/webserver/handlers/main.yml`. It
defines three handlers: `Restart nginx`, `Reload nginx` and `Notify deployment`.

**Your turn**: for each task that carries a `notify:`, write down the handler
it triggers, then check that it follows the lesson's rule.

| Task | Notified handler | What changes |
| --- | --- | --- |
| Installer le paquet nginx | ? | ? |
| Supprimer la conf par défaut conflictuelle | ? | ? |
| Déployer nginx.conf depuis le template | ? | ? |
| Tracer le déploiement | ? | ? |

Two remarks on what you just read:

- `Notify deployment` is not a service: it is a `copy` task that writes
  `/var/log/deploy-notification.log`. A handler can be any task;
- "Déployer la page d'accueil" notifies nothing: nginx serves the new page
  without being reloaded.

## 📚 Exercise 2: predict the handlers, then run

nginx is not installed on web1. **Your turn**: before running the playbook,
predict how many `RUNNING HANDLER` banners will show. Then run:

```bash
ansible-playbook labs/roles/handlers-meta/playbook.yml
```

Excerpt of the output:

```text
RUNNING HANDLER [webserver : Restart nginx] ************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Reload nginx] *************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Notify deployment] ********************************
changed: [web1.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=10   changed=9    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The three handlers run **once each**, at the end of the role's tasks.
`Reload nginx` is notified by two tasks, but runs only once.

Check that the page is served:

```bash
curl http://web1.lab/
```

```text
<h1>Hello from web1.lab</h1>
```

**Your turn**: predict the `PLAY RECAP` line of a second run with no change,
then run the same playbook again. You should get `changed=0` and no
`RUNNING HANDLER` banner: no task changes, so nothing notifies the handlers.

## 📚 Exercise 3: a handler that succeeds, a service that refuses

Change the listening port for this run only, with `-e`. **Your turn**: predict
which handlers will run, then run:

```bash
ansible-playbook labs/roles/handlers-meta/playbook.yml -e webserver_listen_port=8081
```

```text
RUNNING HANDLER [webserver : Reload nginx] *************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Notify deployment] ********************************
changed: [web1.lab]
```

The template and the trace carry the port: they change, so `Reload nginx` and
`Notify deployment` run. The package did not change: `Restart nginx` does not
run. Everything is green. Yet test the new port:

```bash
curl http://web1.lab:8081/
```

`curl` gets no answer. **Your turn**: diagnose with these three commands. What
does the trace say, which port does nginx really listen on, and why?

```bash
ansible web1.lab -b -m ansible.builtin.command -a "cat /var/log/deploy-notification.log"
ansible web1.lab -b -m ansible.builtin.command -a "ss -tlnp"
ansible web1.lab -b -m ansible.builtin.command -a "tail -1 /var/log/nginx/error.log"
```

```text
Deployment completed
Host: web1.lab
Webserver port: 8081

LISTEN 0      511          0.0.0.0:80        0.0.0.0:*    users:(("nginx",...

[emerg] 7268#7268: bind() to 0.0.0.0:8081 failed (13: Permission denied)
```

The trace says 8081, but nginx still listens on 80. A `reloaded` sends nginx a
signal and returns. nginx then reads the new configuration, cannot open port
8081, and keeps the old one. The refusal comes from SELinux: on AlmaLinux, a
web server may only listen on some ports. List them, then look in the output
for the `http_port_t` and `http_cache_port_t` lines:

```bash
ansible web1.lab -b -m ansible.builtin.command -a "semanage port -l"
```

```text
http_cache_port_t              tcp      8080, 8118, 8123, 10001-10010
http_port_t                    tcp      80, 81, 443, 488, 8008, 8009, 8443, 9000
```

A `changed` handler says Ansible sent the order, not that the service applied
it. Only a test against the service itself proves it. That is why the lesson
puts a test after a `meta: flush_handlers`.

**Your turn**: run the playbook again with an allowed port, `8008`, then check
with `curl http://web1.lab:8008/` that the page answers.

## 📚 Exercise 4: a fake change

The "Tracer le déploiement" task writes stable content: the host and the port.
That is what makes it idempotent. Here is what happens with a timestamp. Run
the same command twice; it writes the current time to a file:

```bash
ansible web1.lab -m ansible.builtin.copy -a "dest=/tmp/trace-horodatee.txt content={{ now() }}"
ansible web1.lab -m ansible.builtin.copy -a "dest=/tmp/trace-horodatee.txt content={{ now() }}"
```

**Your turn**: note the state reported by the second run. Both report
`CHANGED`: the content differs every time, so `copy` writes every time. In a
role, such a task would notify its handler on every run, even when nothing
moved. That is the ops complaint in the challenge scenario.

## 📚 Exercise 5: the role's identity card

Open `labs/roles/handlers-meta/roles/webserver/meta/main.yml`. **Your turn**:
find the minimum Ansible version required, the declared platforms and the list
of dependencies.

Then run `ansible-lint` on the role:

```bash
ansible-lint labs/roles/handlers-meta/roles/webserver
```

```text
Passed: 0 failure(s), 0 warning(s) in 7 files processed of 7 encountered. Profile 'production' was required, and it passed.
```

The repository requires the `production` profile, the strictest, in its
`ansible-lint` configuration: the role passes it.

**Your turn**: delete the `min_ansible_version` line from `meta/main.yml`,
predict what `ansible-lint` will answer, then run it again.

```text
schema[meta]: $.galaxy_info 'min_ansible_version' is a required property.
...
Failed: 1 failure(s), 0 warning(s) in 7 files processed of 7 encountered. Profile 'production' was required, but 'min' profile passed.
```

Then put the file back as it was: the challenge uses this same role.

```bash
git restore labs/roles/handlers-meta/roles/webserver/meta/main.yml
```

## 🧹 Clean up

Remove what the course put on web1. The `nginx` package pulls in two others,
`nginx-core`, which carries the service, and `nginx-filesystem`: remove all
three.

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.builtin.shell -a "rm -f /var/log/webserver-deploy.log /var/log/deploy-notification.log /tmp/trace-horodatee.txt"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=80/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8081/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8008/tcp permanent=true immediate=true state=disabled"
```

The course did not touch db1. The challenge is therefore intact:

```bash
dsoxlab check roles-handlers-meta
```

The score is 0: this is the expected result.

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`listen:`** on a handler: several handlers listen to the same notification
  name.
- **`force_handlers: true`** at play level: pending handlers run even if a task
  fails afterwards.
- **`dependencies:`** in `meta/main.yml`: other roles to run **before** yours.
  Covered in the dependencies lab.
