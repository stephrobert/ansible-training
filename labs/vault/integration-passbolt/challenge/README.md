# The shared spreadsheet of passwords has to die

## The situation

Your playbooks get their infrastructure secrets from a proper secret server. The
humans do not. The SaaS accounts, the third-party API keys, the certificate
passphrases and the admin login everyone uses live in a spreadsheet on a shared
drive, because the team needs to read them with their eyes, not just from a
playbook. Those secrets need a home that serves both: a web UI a human will
actually use, and an interface Ansible can query.

Your mission, from the project directory:

1. Stand up a **local Passbolt** instance with its database, and set up the admin
   account and the **OpenPGP key** that identifies you to it.
2. Have a playbook fetch a secret from it through the dedicated collection,
   authenticating with your private key and passphrase, with **no secret value
   hardcoded** in the YAML.
3. Silence the sensitive tasks so the secret never surfaces in the output or the
   logs, whatever the verbosity.
4. Position the tool against a HashiCorp-style server: its identity model is a
   key per human, not a token per machine. Say which secrets go where.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/integration-passbolt/ (in French)

## 🎯 Challenge — Passbolt: retrieve a secret, and prove it

### ✅ Objective

Write `challenge/solution.yml`: a playbook that authenticates against
your local Passbolt with **your OpenPGP key**, retrieves the secret
**`lab83-demo`** via the `anatomicjc.passbolt` collection, and deposits a
**derived** proof (the length of the password, never its value) into a
local file.

⚠️ **This lab has an irreducible manual part.** Passbolt authenticates
humans by OpenPGP key: the creation of the admin account, the generation of the
key and the creation of the secret go through the web interface. The tests
know it: as long as the server does not respond, the key is not exported
or the passphrase is not in the environment, they go into a
**`skip` with the steps to follow**. They never pass "empty".

### 🔧 Prerequisites (the manual steps, once)

```bash
cd labs/vault/integration-passbolt/
dsoxlab run vault-integration-passbolt   # Passbolt CE + MariaDB, admin créé
```

Then, via the interface (`https://localhost:8443`, self-signed certificate):

1. Finish the admin registration with the link displayed by `register_user`.
2. Generate the account's OpenPGP key during the registration.
3. Create a resource named **`lab83-demo`** with a password.
4. Export the account's private key into
   `labs/vault/integration-passbolt/.passbolt-private.asc` (mode `0600`,
   the file is ignored by Git).

Finally, on the shell side:

```bash
ansible-galaxy collection install -r $ANSIBLE_TRAINING/requirements.yml --no-deps
mise install   # py-passbolt voyage avec ansible-core
export PASSBOLT_PASSPHRASE='<votre passphrase>'
```

### 🧩 Expected contract

| Element | Expectation |
| --- | --- |
| Target | `localhost`, `gather_facts: false`, without `become` |
| URL | env `PASSBOLT_URL`, default `https://localhost:8443`, TLS check disabled (`PASSBOLT_VERIFY: false`, self-signed dev certificate) |
| Private key | read from the lab's `.passbolt-private.asc` (lookup `file`) into `PASSBOLT_PRIVATE_KEY` |
| Passphrase | env `PASSBOLT_PASSPHRASE`, never in the YAML |
| Secret | resource `lab83-demo`, via the lookup `anatomicjc.passbolt.passbolt` |
| Proof | `/tmp/lab83-passbolt-lookup.txt`, mode `0600`, content `Secret length: <n>` |
| Silence | `no_log: true` on any task that manipulates the secret |

### 🧩 Skeleton

```yaml
---
- name: Récupérer un secret Passbolt et en déposer la preuve
  hosts: ???
  connection: local
  gather_facts: false
  become: false                        # ansible.cfg enables it globally: not here

  vars:
    ansible_ssh_private_key_file: null   # localhost does not need the lab SSH key

  tasks:
    - name: Configurer l'accès à Passbolt
      ansible.builtin.set_fact:
        PASSBOLT_BASE_URL: "{{ lookup('env', 'PASSBOLT_URL') | default('???', true) }}"
        PASSBOLT_PRIVATE_KEY: "{{ lookup('file', ???) }}"
        PASSBOLT_PASSPHRASE: "{{ lookup('env', '???') }}"
        PASSBOLT_VERIFY: ???
      no_log: ???

    - name: Récupérer le secret lab83-demo
      ansible.builtin.set_fact:
        demo_secret: "{{ lookup('anatomicjc.passbolt.passbolt', '???').password }}"
      no_log: ???

    - name: Déposer la preuve (longueur, jamais la valeur)
      ansible.builtin.copy:
        dest: ???
        content: "Secret length: {{ ??? }}\n"
        mode: ???
```

> 💡 **Pitfalls**:
>
> - **The lookup is configured by variables, not by its arguments.** It reads
>   `PASSBOLT_BASE_URL`, `PASSBOLT_PRIVATE_KEY`, `PASSBOLT_PASSPHRASE` and
>   `PASSBOLT_VERIFY`. Its named arguments (`uri=`, `username=`…) filter the
>   search on the fields of the resource: `uri=https://localhost:8443` would
>   look for a resource whose URI is that address.
> - **`set_fact`, not `vars:`**: the lookup reads these variables as they are,
>   without evaluating them. In `vars:`, it would receive the text
>   `{{ lookup('file', …) }}` instead of the key, and stop on
>   "Expected: ASCII-armored PGP data".
> - **The private key is a file, not a hardcoded variable**: a YAML that
>   embeds a PGP block is a YAML that ends up in Git.
> - **`no_log: true`** on both `set_fact`: without it, `-v` displays the key,
>   the passphrase and the secret.
> - **Path of the key**: `solution.yml` is played from the repo root; use a
>   path relative to `playbook_dir` or an absolute one.
> - **`PASSBOLT_VERIFY: false`** only because the dev certificate is
>   self-signed. In production, never.
> - **`ansible_ssh_private_key_file: null`**: the lab inventory defines
>   the SSH key via `inventory_dir`, which the implicit `localhost` cannot
>   resolve. Without this neutralization, the play crashes before its 1st task.

### 🚀 Launch

```bash
export PASSBOLT_PASSPHRASE='<votre passphrase>'
ansible-playbook labs/vault/integration-passbolt/challenge/solution.yml
cat /tmp/lab83-passbolt-lookup.txt
```

### 🧪 Validation

```bash
pytest -v labs/vault/integration-passbolt/challenge/tests/
```

Reachable server + key + passphrase present: the tests replay your
playbook and check the proof on the system (existence, mode `0600`,
consistent length, no cleartext secret in the YAML). Otherwise: an explicit
`skip`, never a false green.

### 🧹 Reset

```bash
dsoxlab clean vault-integration-passbolt
rm -f /tmp/lab83-passbolt-lookup.txt
```

### 💡 Going further

- **Passbolt vs HashiCorp Vault**: Passbolt targets the **human teams**
  (rich UI, sharing per group), Vault targets the **runtime** (dynamic
  secrets for services). Many organizations use both.
- **Bot account**: to automate without MFA, create a dedicated account with its
  own key and minimal rights.
- **Backup of the OpenPGP key**: without it, your secrets are lost.
