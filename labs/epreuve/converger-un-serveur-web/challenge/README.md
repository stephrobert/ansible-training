# Mission: serve a page on both web servers

## The situation

The web team hands you two new servers, web1.lab and web2.lab. They want a home
page that tells which machine answered, to spot at a glance the server behind a
request. Two accounts must also exist there. A third account is on the list,
but it is disabled.

Everything goes through a playbook the team can replay safely.

## What you are given

Everything is in `labs/epreuve/converger-un-serveur-web/`:

- `fourni/hosts.yml`: the inventory of the lab machines. It declares no
  `webservers` group.
- `fourni/comptes.yml`: the list of accounts, each with a name (`nom`), a
  comment (`commentaire`) and a `desactive` (disabled) field.

Do not modify the files in `fourni/`. Neither server has a web server, and the
http service is closed in their firewall.

Before you start, check that the machines answer:

```bash
cd $ANSIBLE_TRAINING
ansible all -m ansible.builtin.ping
```

## What you deliver

At least two files, in the assessment directory:

1. `inventory/hosts.yml`: a copy of `fourni/hosts.yml`, completed with a
   `webservers` group that contains web1.lab and web2.lab.
2. `challenge/solution.yml`: a playbook that targets the `webservers` group and
   reads `fourni/comptes.yml`. The account list stays in the `comptes`
   variable: the tests replay your playbook with another list, passed with
   `-e`.

Run the playbook from the assessment directory:

```bash
cd $ANSIBLE_TRAINING/labs/epreuve/converger-un-serveur-web
ansible-playbook -i inventory/ challenge/solution.yml
```

## The expected state

On web1.lab and on web2.lab:

- nginx is installed, started, and starts at boot;
- the `http` service is open in firewalld, in the running and in the
  permanent configuration;
- the page served at the site root contains the short name of the machine
  (`web1` or `web2`), and only its own;
- the accounts whose `desactive` is `false` exist; the disabled account does
  not.

And for the playbook:

- a second run shows `changed=0` on both servers;
- if an unreachable machine joins the `webservers` group, web1.lab and web2.lab
  still finish the play.

## Check your work

```bash
dsoxlab check
```

The result gives a verdict per check, without details. To start over from the
initial state:

```bash
dsoxlab reset
```
