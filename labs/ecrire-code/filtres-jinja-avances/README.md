# Lab 27 — Advanced Jinja2 filters (`regex`, `b64`, `flatten`, `hash`, `password_hash`, `json_query`)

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

🔗 [**Advanced Ansible Jinja2 filters**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/filtres-jinja/) (in French)

Beyond the **essential filters** (`default`, `combine`, `selectattr`, `map`),
Ansible provides filters for more specific cases:

- **`regex_search` / `regex_findall` / `regex_replace`**: extract or replace
  text with a regular expression.
- **`b64encode` / `b64decode`**: Base64 encoding, for an HTTP header or a
  Kubernetes Secret.
- **`flatten`**: flatten a list of lists.
- **`hash`**: fingerprint of a string (SHA1, SHA256…).
- **`password_hash`**: password hashed in the `/etc/shadow` format.
- **`json_query`** (`community.general` collection): extract data from JSON
  with the JMESPath syntax.
- **`ipaddr`** (`ansible.utils` collection): work with IP addresses and
  networks.

All these filters run on the **control node**, never on the targets.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Extract** part of a string with `regex_search` and `regex_findall`.
2. **Encode** a secret in Base64 for a Kubernetes manifest or a header.
3. **Flatten** a nested list with `flatten` and compute a fingerprint with `hash`.
4. **Hash** a user password with `password_hash('sha512')`.
5. **Filter** JSON with `json_query` and work with networks using `ipaddr`.

## 🔧 Preparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
ansible-galaxy collection install -r requirements.yml --no-deps
```

## 📚 Exercise 1 — `regex_search`: extract part of a string

Create `labs/ecrire-code/filtres-jinja-avances/lab.yml`:

```yaml
---
- name: Demo filtres avances
  hosts: db1.lab
  gather_facts: true
  tasks:
    - name: Extraire la version majeure
      ansible.builtin.debug:
        msg: "Major : {{ ansible_facts['distribution_version'] | regex_search('^(\\d+)\\.', '\\1') | first }}"

    - name: Extraire l IP depuis un texte libre
      vars:
        log_line: "Connection from 192.168.1.42 on port 22"
      ansible.builtin.debug:
        msg: "IP detectee : {{ log_line | regex_search('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"

    - name: Extraire toutes les IPs d un texte
      vars:
        log_text: "Source 10.0.0.1 dest 192.168.1.42 then 172.16.0.5"
      ansible.builtin.debug:
        msg: "IPs : {{ log_text | regex_findall('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"
```

**Run**:

```bash
ansible-playbook labs/ecrire-code/filtres-jinja-avances/lab.yml
```

🔍 **Observation**: `Major : 9`, `IP detectee : 192.168.1.42`, then the list
of the three addresses.

- `regex_search('pattern')` returns the **first** match, or `None` when there
  is none.
- With a group and `'\\1'`, it returns a **list** of the captured groups:
  hence the `| first`.
- `regex_findall('pattern')` returns **every** match, as a list.

**Escaping**: inside double quotes, YAML turns `\\` into `\`. You therefore
write `\\d` so that the regular expression receives `\d`.

## 📚 Exercise 2 — `regex_replace`: replace

Add this block at the end of `tasks:`:

```yaml
    - name: Demo regex_replace
      vars:
        fqdn: "web1.lab.example.com"
      block:
        - name: Extraire le nom court
          ansible.builtin.debug:
            msg: "{{ fqdn | regex_replace('\\..*$', '') }}"

        - name: Remplacer les deux derniers elements du domaine
          ansible.builtin.debug:
            msg: "{{ fqdn | regex_replace('\\.[^.]+\\.[^.]+$', '.prod.example.com') }}"
```

Run the playbook again.

🔍 **Observation**: the first task prints `web1`, the second
`web1.lab.prod.example.com`: the pattern only targeted `.example.com`, the last
two items. `regex_replace('pattern', 'replacement')` replaces **every** match,
like `re.sub` in Python.

**Your turn**: add a task that turns `fqdn` into `web1.prod.example.com` by
replacing everything after the first dot.

## 📚 Exercise 3 — `b64encode` / `b64decode`

Add this block at the end of `tasks:`:

```yaml
    - name: Demo base64
      vars:
        secret: "p@ssw0rd-very-secret-2026"
      block:
        - name: Encoder
          ansible.builtin.debug:
            msg: "{{ secret | b64encode }}"

        - name: Decoder
          ansible.builtin.debug:
            msg: "{{ 'cEBzc3cwcmQtdmVyeS1zZWNyZXQtMjAyNg==' | b64decode }}"

        - name: Generer un manifest Kubernetes Secret
          ansible.builtin.copy:
            content: |
              apiVersion: v1
              kind: Secret
              metadata:
                name: db-credentials
              type: Opaque
              data:
                password: {{ secret | b64encode }}
            dest: /tmp/secret.yml
            mode: "0600"
```

Run the playbook again, then read the manifest:

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/secret.yml"
```

🔍 **Observation**: encoding gives `cEBzc3cwcmQtdmVyeS1zZWNyZXQtMjAyNg==`, and
decoding returns the original text. Kubernetes expects the values of `data:` in
Base64. Base64 is **not** encryption: anyone can decode it. The file therefore
stays `0600`.

## 📚 Exercise 4 — `flatten`: flatten a list of lists

Add this block at the end of `tasks:`:

```yaml
    - name: Demo flatten
      vars:
        nested: [[80, 443], [8080, [9090, 9100]]]
      block:
        - name: Aplatir tous les niveaux
          ansible.builtin.debug:
            msg: "{{ nested | flatten }}"

        - name: Aplatir un seul niveau
          ansible.builtin.debug:
            msg: "{{ nested | flatten(levels=1) }}"
```

Run the playbook again.

🔍 **Observation**: without an argument, `flatten` goes down **every** level
and returns `[80, 443, 8080, 9090, 9100]`. With `levels=1`, it only removes
one and returns `[80, 443, 8080, [9090, 9100]]`.

**Your turn**: with three service lists `[nginx, redis]`, `[postgresql]` and
`[redis, haproxy]`, write a task that prints a single list **without
duplicates**. Chain `flatten` and `unique`.

## 📚 Exercise 5 — `hash`: compute a fingerprint

Add this task at the end of `tasks:`:

```yaml
    - name: Demo hash
      ansible.builtin.debug:
        msg:
          - "sans argument : {{ 'release-2.4.1' | hash }}"
          - "sha1 : {{ 'release-2.4.1' | hash('sha1') }}"
          - "sha256 : {{ 'release-2.4.1' | hash('sha256') }}"
```

Run the playbook twice.

🔍 **Observation**: the first two lines are identical: without an argument,
`hash` uses `sha1`. The `sha256` line is
`e80a0bba7226b3800071093bb3bd8490f38aff7907cb1a4717172708bac0f505`, and does
not change from one run to the next: the same text always gives the same
fingerprint. It is useful to build a stable identifier, not for a password.

## 📚 Exercise 6 — `password_hash`: hash a password

Add this block at the end of `tasks:`:

```yaml
    - name: Demo password_hash
      vars:
        plain_password: "MotDePasseUtilisateur"
      block:
        - name: Hash SHA-512 sans salt
          ansible.builtin.debug:
            msg: "{{ plain_password | password_hash('sha512') }}"

        - name: Hash SHA-512 avec un salt fixe
          ansible.builtin.debug:
            msg: "{{ plain_password | password_hash('sha512', 'saltalice2024') }}"
```

Run the playbook twice and compare the hashes.

🔍 **Observation**: both hashes start with `$6$`, the SHA-512 format of
`/etc/shadow` that the `ansible.builtin.user` module expects in `password:`.

- **Without a salt**, Ansible draws a random one at each call: the first hash
  changes at every run, and the `user` module reports `changed` every time.
- **With a fixed salt**, the second hash is identical from one run to the next.

The salt only accepts letters, digits, `.` and `/`. Pick one **per account**:
a shared salt gives the same hash to two accounts that have the same password.
The password itself comes from a variable encrypted with Ansible Vault, and the
task carries `no_log: true`:

```yaml
- name: Definir le mot de passe d alice
  become: true
  ansible.builtin.user:
    name: alice
    password: "{{ alice_password | password_hash('sha512', 'saltalice2024') }}"
  no_log: true
```

The other solution is `update_password: on_create`: the password is only set
when the account is created.

## 📚 Exercise 7 — `json_query` (the `jq` equivalent)

`json_query` navigates JSON with the **JMESPath** syntax. Add this block at the
end of `tasks:`:

```yaml
    - name: Demo json_query
      vars:
        response:
          items:
            - { id: 1, name: alice, roles: [admin, dev] }
            - { id: 2, name: bob, roles: [dev] }
            - { id: 3, name: charlie, roles: [admin] }
            - { id: 4, name: dave, roles: [readonly] }
      block:
        - name: Extraire les noms des admins
          ansible.builtin.debug:
            msg: "{{ response | community.general.json_query(\"items[?contains(roles, 'admin')].name\") }}"

        - name: Extraire les ids et noms
          ansible.builtin.debug:
            msg: "{{ response | community.general.json_query('items[*].{id: id, name: name}') }}"
```

Run the playbook again.

🔍 **Observation**: the first task prints `['alice', 'charlie']`.
`items[?contains(roles, 'admin')].name` reads: in `items`, keep the items whose
`roles` contains `admin`, then take `name`. You use it to read the JSON answer
of an API called with `uri:`.

**The same result in Jinja2**: `response['items'] | selectattr('roles',
'contains', 'admin') | map(attribute='name') | list`, often more readable for
simple cases.

## 📚 Exercise 8 — `ipaddr` (IP addresses and networks)

Add this block at the end of `tasks:`:

```yaml
    - name: Demo ipaddr (collection ansible.utils)
      vars:
        network: "192.168.1.0/24"
      block:
        - name: Premiere IP utilisable
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('first_usable') }}"

        - name: Derniere IP utilisable
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('last_usable') }}"

        - name: Nombre d adresses
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('size') }}"

        - name: Verifier si une IP est dans le reseau
          ansible.builtin.debug:
            msg: "192.168.1.42 dans {{ network }} : {{ '192.168.1.42' | ansible.utils.ipaddr(network) }}"

        - name: Reseau /16 qui contient ce /24
          ansible.builtin.debug:
            msg: "{{ (network | split('/'))[0] | ansible.utils.ipsubnet(16) }}"
```

Run the playbook again.

🔍 **Observation**: `192.168.1.1`, `192.168.1.254`, `256`, then
`192.168.1.42 dans 192.168.1.0/24 : 192.168.1.42` and `192.168.0.0/16`. An
address outside the tested network returns an empty string with
`ipaddr(network)`.

**The parent network is not asked of `ipaddr`.** `ipaddr('network/16')` does
not exist: the filter fails on `unsupported operand type(s) for +:
'NoneType' and 'str'`. `ipsubnet(16)` applied to the CIDR fails too
(`Requested subnet size of 16 is invalid`), because it looks for a /16
**inside** the /24. So you give it the address alone, without its prefix.

## 📚 Exercise 9 — The trap: filters outside `ansible-core`

`json_query` comes from **`community.general`** and `ipaddr` from
**`ansible.utils`**: `ansible-core` alone includes neither. The repo's
`requirements.yml` declares them, hence the command of the preparation:

```bash
ansible-galaxy collection install -r requirements.yml --no-deps
```

**The collection is not enough.** These filters import a Python library:
`jmespath` for `json_query`, `netaddr` for `ipaddr` and `ipsubnet`. It must be
installed in **ansible-core's Python**, not the system's. Without it, the
filter fails on `You need to install "jmespath" prior to running json_query
filter` or on `Failed to import the required Python library (netaddr)`. The
repo's `mise.toml` installs them along with ansible-core (`mise install`). If
you installed ansible-core another way, add them to the same environment, for
example `pipx inject ansible-core jmespath netaddr`.

**Convention**: **always** write the full name of a filter that does not come
from `ansible-core`: `community.general.json_query`, `ansible.utils.ipaddr`.

## 🔍 Observations to note

- **`regex_search('pattern', '\\1')`** = extract a captured group, returned as a list.
- **`b64encode`** / **`b64decode`** = Base64, an encoding and not encryption.
- **`flatten`** flattens every level; **`flatten(levels=1)`** only one.
- **`hash`** = stable fingerprint, `sha1` by default.
- **`password_hash('sha512', salt)`** = `/etc/shadow`-compatible hash,
  reproducible with a fixed salt per account.
- **`json_query`** (community.general) and **`ipaddr`** (ansible.utils) need
  their collection and a Python library (`jmespath`, `netaddr`).

## 🤔 Reflection questions

1. You want to generate a Kubernetes `Secret` manifest from the variables
   `username` and `password`. Which filter pipeline?

2. `password_hash('sha512')` generates a different hash at each run without a
   fixed salt. Why is this an **idempotence** problem for the `user:` module?
   What are the two solutions?

3. You read a large JSON document (output of a REST API). When should you
   prefer `json_query` (JMESPath) over `selectattr` + `map` (Jinja2)?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md) for the pytest+testinfra validation.

## 💡 Going further

- **`urlencode`**: encode a string to place it in a URL.
- **`from_yaml` / `to_yaml`**: go from YAML text to a structure, and back;
  useful to read the output of a `command:`.
- **Custom filter**: you can write your own Python filter in
  `filter_plugins/`. Keep it for cases the official filters do not cover.

## 🔍 Linting with `ansible-lint`

Before running pytest, check the quality of your `lab.yml` and your
`challenge/solution.yml` with **`ansible-lint`**:

```bash
# Lint your lab file (guided tutorial)
ansible-lint labs/ecrire-code/filtres-jinja-avances/lab.yml

# Lint your challenge solution
ansible-lint labs/ecrire-code/filtres-jinja-avances/challenge/solution.yml

# Production profile (the strictest, RHCE 2026 target)
ansible-lint --profile production labs/ecrire-code/filtres-jinja-avances/challenge/solution.yml
```

If `ansible-lint` returns `Passed: 0 failure(s), 0 warning(s)`, your code
follows best practices: explicit FQCN, `name:` on every task, file modes as
strings, idempotence respected, deprecated modules avoided.

> 💡 **CI tip**: integrate `ansible-lint --profile production` into a
> pre-commit hook to block any commit that would introduce anti-patterns.

## 🧹 Cleanup

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/secret.yml state=absent"
```
