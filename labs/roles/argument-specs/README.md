# Lab 61: roles, `argument_specs` (input validation)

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

🔗 [**Ansible argument specs: validate a role's inputs**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/argument-specs/) (in French)

The lesson introduces `meta/argument_specs.yml`: it describes a role's input
variables (type, allowed values, whether they are required), and Ansible
checks them before the first task. This course has you observe it on a real
role, then shows four limits you need to know:

- the validation is stricter than the modules;
- it checks a type, it does not convert the value;
- `required: true` accepts an empty string;
- the file's `default:` documents, it sets no value.

The lab ships a complete role, `roles/webserver`, and a `playbook.yml` that
applies it to **web1.lab** on port 8081. The course works on web1. The
challenge is about **db1.lab**: leave it alone during the course.

## 🔧 Setup

Start the lab. The session opens on your workstation, at the root of the
repository:

```bash
dsoxlab run roles-argument-specs
```

Check that web1 answers:

```bash
ansible web1.lab -m ansible.builtin.ping
```

## 📚 Exercise 1: the role's documentation

Open `labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml`. Each
option carries a `type:`, often a `default:` and a `description:`, sometimes a
`choices:` list.

The same file is the role's documentation. Display it:

```bash
ansible-doc -t role -r labs/roles/argument-specs/roles webserver
```

```text
ENTRY POINT: *main* - Installer et configurer nginx avec validation
...
Options (= indicates it is required):
...
- webserver_service_state  État souhaité du service
          choices: [started, stopped, restarted, reloaded]
          default: started
          type: str

- webserver_state  État du paquet
          choices: [present, absent, latest]
          default: present
          type: str
```

`main` is the entry point: it validates `tasks/main.yml`.

**Your turn**: in this output, find the options that have a `choices:` list,
the type of `webserver_listen_port`, and the required options. Hint for the
last question: the legend says a required option carries a `=`.

## 📚 Exercise 2: a valid run

Run the lab's playbook:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml
```

```text
TASK [webserver : Validating arguments against arg spec 'main' - Installer et configurer nginx avec validation] ***
ok: [web1.lab]

TASK [webserver : Installer le paquet nginx] ***********************************
changed: [web1.lab]
...
PLAY RECAP *********************************************************************
web1.lab                   : ok=9    changed=7    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

You wrote no validation task: Ansible adds the first task itself, as soon as
the role has a `meta/argument_specs.yml`.

Check that the page is served:

```bash
curl http://web1.lab:8081/
```

```text
<h1>Hello from web1.lab</h1>
```

## 📚 Exercise 3: stricter than the module

The `ansible.builtin.dnf` module accepts `state: installed`, a synonym of
`present`. **Your turn**: the role passes this value as is to the module.
Predict whether the play accepts it, then run:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_state=installed
```

```text
TASK [webserver : Validating arguments against arg spec 'main' - Installer et configurer nginx avec validation] ***
[ERROR]: Task failed: Action failed: Validation of arguments failed:
value of webserver_state must be one of: present, absent, latest, got: installed
...
web1.lab                   : ok=0    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

The rejection names the variable, the value received and the allowed values.
It comes from the role's `choices:` list, not from the module. The role sets
its own contract: a value the module would have accepted can be refused there.

## 📚 Exercise 4: early or late

Pass a wrong value to `webserver_service_state`, which only the role's last
task uses:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_service_state=enabled
```

The play stops at the validation task, with `ok=0`.

Now move the spec file away, for one try:

```bash
mv labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml.off
```

**Your turn**: predict at which task the play fails this time, then run the
same command again.

```text
TASK [webserver : Démarrer et activer nginx] ***********************************
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "value of state must be one of: reloaded, restarted, started, stopped, got: enabled"}

PLAY RECAP *********************************************************************
web1.lab                   : ok=6    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

Six tasks ran before the error. Here they changed nothing, because nginx was
already in place. On a fresh machine, the package, the configuration and the
firewall would have been modified before the failure. The error comes from
the `systemd_service` module and no longer mentions `webserver_service_state`.

Run `ansible-lint` on the role without its spec:

```bash
ansible-lint labs/roles/argument-specs/roles/webserver
```

```text
Passed: 0 failure(s), 0 warning(s) in 7 files processed of 8 encountered. Profile 'production' was required, and it passed.
```

The `production` profile passes: it does not require a
`meta/argument_specs.yml`. Writing one is up to you.

Put the file back before going on:

```bash
mv labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml.off labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml
```

## 📚 Exercise 5: a type checked, not converted

`webserver_listen_port` is declared `type: int`. Try a value that is not a
number:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_listen_port=abcd
```

```text
argument 'webserver_listen_port' is of type str and we were unable to convert to int: "'abcd'" cannot be converted to an int
```

A value passed with `-e` is always a string. **Your turn**: predict whether
`-e webserver_listen_port=8008` passes the validation, then check in check
mode, without changing anything on web1:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check -e webserver_listen_port=8008
```

The validation passes: the string `"8008"` can become an integer. But it is
not converted. Inside the role, the variable stays the string `"8008"`. For a
template, that changes nothing. For a calculation or a numeric comparison in a
task, add the `| int` filter.

## 📚 Exercise 6: `required: true`

Add a required option at the end of
`labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml`, aligned
with the other options:

```yaml
      webserver_admin_email:
        type: str
        required: true
        description: Adresse de l'administrateur
```

Run the playbook in check mode, without defining the variable:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check
```

```text
missing required arguments: webserver_admin_email
```

**Your turn**: predict the answer with an empty value, then run:

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check -e webserver_admin_email=""
```

The play passes, with `failed=0`. `required: true` checks that the variable
exists, not that it holds something. To refuse an empty string, you need an
`ansible.builtin.assert` task at the start of the role.

The challenge uses this same role. Put the file back as it was:

```bash
git restore labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml
```

## 🔍 `default:` sets no value

`webserver_listen_port` has `default: 80` in `argument_specs.yml` **and** in
`defaults/main.yml`. Only the latter gives the value. If you change the
`default:` in `argument_specs.yml`, the role still uses the one from
`defaults/main.yml`. If you remove the variable from `defaults/main.yml`, it no
longer exists, and the first task that reads it fails with
`'webserver_listen_port' is undefined`. So keep both values identical: one
documents, the other acts.

## 🧹 Clean up

Remove what the course put on web1:

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m community.general.seport -a "ports=8081 proto=tcp setype=http_port_t state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8081/tcp permanent=true immediate=true state=disabled"
```

The role had allowed port 8081 in SELinux: the third command removes that
permission.

Check that the role is back to its original state. The command must print
nothing:

```bash
git status --short labs/roles/argument-specs
```

The course did not touch db1. The challenge is therefore intact:

```bash
dsoxlab check roles-argument-specs
```

The score is 0: this is the expected result.

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **Several entry points**: a role with `tasks/install.yml` documents that
  entry point under an `install:` key, next to `main:`.
- **`type: dict` with `options:`**: validates the inner structure of a
  dictionary.
- **Value ranges**: `argument_specs` cannot say "between 1 and 65535". An
  `ansible.builtin.assert` task at the top of `tasks/main.yml` does it.
