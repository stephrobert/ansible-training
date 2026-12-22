# Staging keeps leaking into the production config

## The situation

The service catalogue is a single list: name, port, tier. Five entries today,
forty next quarter. The file feeding production monitoring is maintained by
hand from that list, and the last update slipped a staging port into it.
Nobody noticed until monitoring woke someone at 3 a.m. over a service that was
not in production. The catalogue is right. Copying it by hand is what fails.
So you generate the production view from the catalogue itself.

You write `challenge/solution.yml` in the repository, on your workstation.
The playbook targets **db1.lab**, and the tests run it from the repository
root.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/types-collections/ (in French)

## ✅ Mission

Write `challenge/solution.yml`. It targets **db1.lab** and carries this
catalogue in its variables, unchanged:

```yaml
services:
  - { name: gateway, port: 8443, tier: production }
  - { name: search, port: 9200, tier: staging }
  - { name: billing, port: 8081, tier: production }
  - { name: metrics, port: 9090, tier: dev }
  - { name: queue, port: 5672, tier: production }
```

After it runs, db1.lab is in this state:

1. **`/tmp/services-production.txt` exists** and holds only the services of
   the `production` tier, one `<name>:<port>` line per service, in catalogue
   order, and nothing else.
2. **The `search` and `metrics` services are not in it.** The filtering is
   done on the list's `tier` field, not by removing lines by hand: if the
   catalogue changes, the file follows.
3. **A second run of the playbook changes nothing**: the `PLAY RECAP` shows
   `changed=0`.

The moves are those of exercises 4 and 5 of the course: a filter on a field,
then a `{% for %}` loop in the `content:` of a `copy` task.

## 🚀 Run

From the root of the repository:

```bash
ansible-playbook labs/ecrire-code/types-collections/challenge/solution.yml
```

Read the file it produced:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/services-production.txt"
```

```text
db1.lab | CHANGED | rc=0 >>
gateway:8443
billing:8081
queue:5672
```

## 🧩 Stuck?

```bash
dsoxlab hint ecrire-code-types-collections
```

Each hint costs points on the final score.

## 🧪 Validation

```bash
dsoxlab check ecrire-code-types-collections
```

The tests check that the file exists, that it contains neither `search` nor
`metrics`, that its lines are exactly the three expected ones in that order,
and that a second run of your playbook changes nothing. One test also runs
your playbook again with another catalogue, passed with `-e`: the file must
follow, then it is put back in the state the mission describes.

## 🧹 Start over

```bash
dsoxlab clean ecrire-code-types-collections
```

Removes `/tmp/services-production.txt` and the file from exercise 5 of the
course (`/tmp/tc-comptes.txt`).

## 💡 Going further

- **Without `selectattr`**: the Jinja2 loop accepts a condition. On the
  course's `comptes` list: `{% for c in comptes if c.shell == '/bin/bash' %}`.
  Handy when the filter combines several fields.
- **Sorting**: add `| sort(attribute='port')` after the filter to order the
  services by port. Mind that this challenge's tests expect catalogue order.
- **`dict2items` filter**: to loop over a dict of dicts rather than a list of
  dicts.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/types-collections/challenge/solution.yml
   ```
