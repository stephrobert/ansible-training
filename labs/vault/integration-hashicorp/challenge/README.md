# An admin left, and nobody can say what she could read

## The situation

The offboarding checklist asked a simple question and the team could not answer
it: which secrets did she have access to, and which ones are now compromised? Every
secret in the repository is encrypted with a vault password she had, so the answer
is "all of them", and the fix is to rotate everything by hand. There is no audit
trail, no rotation, no expiry. Ansible Vault protects a file. It does not manage a
secret's life.

Your mission, from the project directory:

1. Stand up a **local secret server** (HashiCorp Vault or its open-source fork)
   and store the application's credentials in it, so the secret lives in a system
   that can log, rotate and expire it.
2. Have a playbook **read** the secret at run time through the dedicated
   collection, with the mount point stated explicitly and **no secret value
   written in the YAML**, ever.
3. Keep the setup swappable between the two implementations: the API is the same,
   and the licence question should not rewrite your playbooks.
4. Be able to say why the dev root token has no place in a pipeline, and what
   AppRole gives instead.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/integration-hashicorp-vault/ (in French)

## 🎯 Challenge — HashiCorp Vault / OpenBao: KV v2 lookup, proven

### ✅ Objective

Write `challenge/solution.yml`: a playbook that retrieves **at runtime**
the two secrets created in the local Vault (`db_password` and `api_key`,
path `secret/lab82`) via the `community.hashi_vault.vault_kv2_get` lookup,
and that deposits the **derived proof** (the lengths, never the values)
into a local file.

The tests require a **running Vault**: they query its
API themselves to check that what your playbook wrote matches the secrets
actually stored. Without a server, they fail and tell you how to start it:
nothing passes "empty".

### 🔧 Prerequisites (the lab infrastructure)

```bash
cd $ANSIBLE_TRAINING
mise install                              # ansible-core and the hvac Python client
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab run vault-integration-hashicorp   # Vault 2.2.3 dev on 127.0.0.1:8201
```

`dsoxlab run` creates the demo secrets in `secret/lab82`. The dev root token is
`lab82-root`. Export it in your terminal before running the playbook, as in
the course (`export VAULT_TOKEN=lab82-root`): it is not written in the YAML. The
lab publishes Vault on port 8201, not on the lesson's 8200, so that it never
talks to another course's Vault.

### 🧩 Expected contract

| Element | Expectation |
| --- | --- |
| Target | `localhost`, `connection: local`, without `become` |
| Address and token | read from the environment (`VAULT_ADDR`, `VAULT_TOKEN`). The address defaults to `http://127.0.0.1:8201`; the token has no default and appears nowhere in the YAML |
| Lookup | `community.hashi_vault.vault_kv2_get`, path `lab82`, explicit `engine_mount_point` |
| Proof | `/tmp/lab82-vault-lookup.txt`, mode `0600`, containing exactly the two lines `db_password length: <n>` and `api_key length: <n>` |
| Forbidden | any cleartext secret value, in the YAML as in the proof file |

### 🧩 Skeleton

```yaml
---
- name: Récupérer les secrets depuis Vault et en déposer la preuve
  hosts: ???
  connection: ???
  gather_facts: false
  become: false                        # ansible.cfg l'active globalement : pas ici

  vars:
    ansible_ssh_private_key_file: null   # localhost n'a pas besoin de la clé SSH du lab
    vault_addr: "{{ lookup('env', 'VAULT_ADDR') | default('???', true) }}"
    vault_token: "{{ lookup('env', 'VAULT_TOKEN') }}"
    secrets: "{{ lookup('community.hashi_vault.vault_kv2_get',
                        '???',
                        engine_mount_point='???',
                        url=vault_addr,
                        token=vault_token).secret }}"

  tasks:
    - name: Déposer la preuve (longueurs, jamais les valeurs)
      ansible.builtin.copy:
        dest: ???
        content: |
          db_password length: {{ ??? }}
          api_key length: {{ ??? }}
        mode: ???
```

> 💡 **Pitfalls**:
>
> - **Missing collection**: `couldn't resolve module/action
>   'community.hashi_vault.vault_kv2_get'` means that
>   the collection is not installed:
>   `ansible-galaxy collection install -r $ANSIBLE_TRAINING/requirements.yml --no-deps`
>   installs it.
> - **`.secret`**: the lookup returns a dictionary; the key/value
>   pairs of the KV v2 live under its `secret` key.
> - **Path**: it starts after the mount point. `lab82`, not `secret/lab82`:
>   the lookup adds `secret/data/` itself. `engine_mount_point` defaults to
>   `secret`; the contract asks you to write it so that readers see it.
> - **Mode `0600`**: the proof only contains lengths, but the
>   reflex remains: a file derived from a secret is never deposited as `0644`.
> - **Dev root token**: accepted here only because the server is
>   disposable. In production, a pipeline uses AppRole (exercise 4 of the
>   course), never the root token.
> - **`ansible_ssh_private_key_file: null`**: the lab inventory defines
>   the SSH key via `inventory_dir`, which the implicit `localhost` cannot
>   resolve. Without this neutralization, the play crashes before its 1st task.

### 🚀 Launch

```bash
ansible-playbook labs/vault/integration-hashicorp/challenge/solution.yml
cat /tmp/lab82-vault-lookup.txt
ansible-playbook labs/vault/integration-hashicorp/challenge/solution.yml   # expect changed=0
```

### 🧪 Validation

```bash
dsoxlab check vault-integration-hashicorp
```

The tests read the secrets **directly in Vault** (HTTP API) and
compare: exact lengths in the proof, no cleartext value either
in the proof or in your YAML, no token written in the YAML, the playbook run
again without `VAULT_ADDR` (the default address must lead to the lab's Vault),
and idempotence on the second run.

### 🧹 Reset

```bash
dsoxlab clean vault-integration-hashicorp
rm -f /tmp/lab82-vault-lookup.txt
```

### 💡 Going further

- **AppRole**: add `auth_method='approle'` to the lookup, with a policy that
  allows `secret/data/lab82` (see exercise 4 of the course).
- **`ansible-lint --profile production labs/vault/integration-hashicorp/challenge/solution.yml`**.
