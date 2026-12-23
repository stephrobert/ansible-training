# A status page on db1

## The situation

The monitoring team wants an HTTP page on **db1.lab**, served by Apache httpd, and
readable from the other machines of the lab. You write it from your
workstation, in a playbook: nobody logs into db1 to tinker by hand.

## ✅ What is expected

Write `labs/premiers-pas/premier-playbook/challenge/solution.yml`. Once it has
run, db1.lab is in this state:

| Item | Expected state |
| --- | --- |
| `httpd` package | installed |
| `httpd` service | started, and enabled at boot |
| HTTP (port 80) in firewalld | open now, and still open after a reboot |
| httpd home page (`/var/www/html/index.html`) | contains the text `Hello from db1.lab, Ansible RHCE 2026` |
| `http://db1.lab/` | answers `200` from **control-node.lab**, with that text |
| Second run of the playbook | `changed=0` |

The text must match exactly.

Run the playbook from the root of the repository:

```bash
cd $ANSIBLE_TRAINING
ansible-playbook labs/premiers-pas/premier-playbook/challenge/solution.yml
```

Check it yourself from a machine other than db1, before the check:

```bash
ansible control-node.lab -m ansible.builtin.uri -a "url=http://db1.lab/ return_content=true"
```

## 🧪 Validation

```bash
dsoxlab check premiers-pas-premier-playbook
```

Run your playbook before the check: `check` reads the state of db1.lab,
then runs the playbook once more to verify `changed=0`. It verifies that:

- httpd is installed, started and enabled;
- HTTP is open in firewalld's running configuration **and** in its saved
  configuration;
- `http://db1.lab/` answers `200` from control-node.lab;
- the page contains the expected text;
- a second run changes nothing.

## 🧹 Reset

```bash
dsoxlab clean premiers-pas-premier-playbook
```

db1 starts again without httpd, with HTTP closed. The cleanup also removes what
the course set up on web2.
