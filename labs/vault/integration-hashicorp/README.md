# Lab 82: read secrets from HashiCorp Vault or OpenBao

> **Prerequisites**: Docker, and the repository's Ansible toolchain
> (`mise install` at the root, which also installs the `hvac` Python module).

## Reminder

[**HashiCorp Vault / OpenBao with Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/integration-hashicorp-vault/) (in French)

Ansible Vault encrypts a file with a password. Whoever holds that password
reads everything, and nothing records who read what, or when. A secret server
such as **HashiCorp Vault** keeps the secrets itself, logs every access, and
gives each client only the paths its policy allows.

**OpenBao** is a fork of Vault. Its API is the same for what this lab does
(KV v2 engine, token, AppRole), so a playbook written for one works with the
other. The difference is the licence: Vault is under **BSL 1.1**, which allows
production use except to offer third parties a product that competes with
HashiCorp's paid products; OpenBao is under **MPL-2.0**.

On the Ansible side, the `community.hashi_vault` collection provides the
`vault_kv2_get` lookup. It runs on the machine that runs Ansible, and imports
`hvac` there.

## Objectives

By the end of this lab, you will be able to:

1. Write a secret to the KV v2 engine and read back an older version.
2. Read that secret from a playbook with `vault_kv2_get`, with no value in the
   YAML.
3. Recognise the error of a path that includes the mount point.
4. Replace the root token with AppRole, with a policy that grants a single
   path.

## Preparation

```bash
cd $ANSIBLE_TRAINING
mise install
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab run vault-integration-hashicorp
```

`dsoxlab run` starts the server declared in `lab.yaml`: Vault 2.2.3 in
development mode, container `dsoxlab-ansible-training-vault`, root token
`lab82-root`. It also writes the `secret/lab82` secret, which the challenge
reads.

The server answers on **`http://127.0.0.1:8201`**. The lesson uses 8200,
Vault's default port. The lab uses another one so that it never talks to
another course's Vault already running on that port.

Development mode keeps everything in memory, without TLS, unsealed, with a
known root token. It is only for learning.

Export the address and the token: the `vault` client and the Ansible lookup
both read them from the environment.

```bash
export VAULT_ADDR=http://127.0.0.1:8201
export VAULT_TOKEN=lab82-root
```

To type less, `vault` commands go through an alias to the container:

```bash
alias vault='docker exec -i dsoxlab-ansible-training-vault vault'
vault status
```

`vault status` must show `Sealed  false` and `Version  2.2.3`.

The exercises use the `secret/cours/app` secret. The challenge uses
`secret/lab82`. Write your exercise playbooks in
`labs/vault/integration-hashicorp/challenge/work/`.

## Exercise 1: write a secret and read a version back

Write a secret with two keys, `user` and `password`:

```bash
vault kv put secret/cours/app user=app_cours password=Cours-Vault-2026
```

The output shows `secret/data/cours/app` and `version 1`. The path you type is
`secret/cours/app`, but the API stores the data under `secret/data/…`: that is
the mark of the KV v2 engine.

Now change the password with the same command and another value. Then print
the current password, and the one from version 1, with the `-field=password`
option of `vault kv get`. Find in `vault kv get -help` the option that picks
the version.

<details><summary>Answer</summary>

```bash
vault kv get -field=password secret/cours/app
vault kv get -version=1 -field=password secret/cours/app
```

KV v2 keeps older versions. `vault kv metadata get secret/cours/app` shows
`current_version 2` and the history of both versions.

</details>

## Exercise 2: read the secret from Ansible

Complete this playbook so that it prints the user, the **length** of the
password and the version number, without ever printing the password.

```yaml
---
- name: Lire un secret du cours dans Vault
  hosts: localhost
  connection: local
  gather_facts: false
  become: false
  vars:
    ansible_ssh_private_key_file: null
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', '???') }}"
  tasks:
    - name: Afficher ce qui n'est pas secret
      ansible.builtin.debug:
        msg:
          - "utilisateur : {{ ??? }}"
          - "longueur du mot de passe : {{ ??? }}"
          - "version : {{ app.metadata.version }}"
```

`ansible_ssh_private_key_file: null` cancels the SSH key of the repository's
inventory, which `localhost` cannot resolve. The lookup finds the address and
the token in `VAULT_ADDR` and `VAULT_TOKEN`.

```bash
ansible-playbook labs/vault/integration-hashicorp/challenge/work/lire.yml
```

<details><summary>One solution</summary>

```yaml
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', 'cours/app') }}"
  tasks:
    - name: Afficher ce qui n'est pas secret
      ansible.builtin.debug:
        msg:
          - "utilisateur : {{ app.secret.user }}"
          - "longueur du mot de passe : {{ app.secret.password | length }}"
          - "version : {{ app.metadata.version }}"
```

The lookup returns a dictionary: the secret's keys are under `secret`, the
version information under `metadata`. The playbook prints `version : 2` and
the length of the password you set last.

</details>

The `cours/app` path does not contain `secret/`. The `engine_mount_point`
option says where the engine is mounted, and it defaults to `secret`. Writing
it anyway makes the playbook readable, and becomes mandatory when the engine is
mounted elsewhere, which is common in production.

## Exercise 3: the full-path failure

A colleague wrote the lookup with the path they type in the terminal:

```yaml
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', 'secret/cours/app') }}"
```

Before running it, write down the URL the lookup will query. Change your
playbook, run it, and compare with the URL at the end of the error message.

<details><summary>Answer</summary>

```text
Invalid or missing path ['secret/cours/app'] with secret version 'latest'.
Check the path or secret version: None, on get
http://127.0.0.1:8201/v1/secret/data/secret/cours/app
```

The lookup adds the mount point and `data/` itself. The path you give must
start **after the mount point**, not at the root. Put `cours/app` back.

</details>

## Exercise 4: replace the root token with AppRole

The root token can read and change everything. A pipeline only needs to read
one path. **AppRole** gives a machine two identifiers:

- the `role_id` names the role, like a user name. On its own, it does not let
  anyone log in;
- the `secret_id` acts as a password. It is sensitive, and here it expires
  after 15 minutes.

Vault exchanges them for a token limited by a **policy**.

Create the `ansible-readonly.hcl` file in `challenge/work/`. The policy must
grant only the `read` capability on the data of `secret/cours/app`. Remember
the `data/` from exercise 1.

<details><summary>One solution</summary>

```hcl
path "secret/data/cours/app" {
  capabilities = ["read"]
}
```

</details>

Load the policy, enable AppRole and create the role. The `-` tells `vault` to
read the policy from its standard input, hence the `-i` in the alias:

```bash
cd labs/vault/integration-hashicorp/challenge/work
vault policy write ansible-readonly - < ansible-readonly.hcl
vault auth enable approle
vault write auth/approle/role/ansible-app \
  token_policies=ansible-readonly secret_id_ttl=15m token_ttl=1h
```

Put both identifiers in the variables the collection reads, without printing
them:

```bash
export ANSIBLE_HASHI_VAULT_ROLE_ID=$(vault read -field=role_id auth/approle/role/ansible-app/role-id)
export ANSIBLE_HASHI_VAULT_SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/ansible-app/secret-id)
```

In your playbook from exercise 2, add `auth_method='approle'` to the lookup,
then run it again from this directory with `ansible-playbook lire.yml`. It
must print the same values.

Then change the path to `lab82`, the challenge's secret. Before running it,
predict the result.

<details><summary>Answer</summary>

```text
Forbidden: Permission Denied to path ['lab82']: 1 error occurred:
	* permission denied
, on get http://127.0.0.1:8201/v1/secret/data/lab82
```

The token obtained through AppRole only carries the `ansible-readonly` policy.
`VAULT_TOKEN` still holds the root token, but `auth_method='approle'` makes the
lookup go through AppRole. In continuous integration, the pipeline provides
these two variables as masked variables, and never passes them with `-e`,
which would make them visible in the process list.

</details>

Put `cours/app` back in your playbook.

## Cleanup

```bash
unset ANSIBLE_HASHI_VAULT_ROLE_ID ANSIBLE_HASHI_VAULT_SECRET_ID
unalias vault
cd $ANSIBLE_TRAINING
```

The server keeps everything in memory: `dsoxlab clean vault-integration-hashicorp`
stops it, and the next `dsoxlab run` starts from an empty server where only
`secret/lab82` is written again. Keep it running for the challenge.

## Reflection questions

1. What does Vault bring compared with a file encrypted by Ansible Vault, when
   someone who had access leaves the team?
2. Why must the `secret_id` expire quickly, while the `role_id` can stay the
   same?
3. What is lost if a real server's root token leaks? And a 15-minute
   `secret_id`?

## Final challenge

The challenge ([`challenge/README.md`](challenge/README.md)) has a playbook
read `secret/lab82` and write only the length of both secrets to a protected
file. The tests read the secrets back from Vault, compare the lengths, look for
a value left in clear text and run the playbook again without `VAULT_ADDR` or
`VAULT_TOKEN`.

```bash
dsoxlab challenge vault-integration-hashicorp
dsoxlab check vault-integration-hashicorp
```

## Going further

- **OpenBao**: the lesson shows the same server started with the OpenBao
  image. The challenge playbook works unchanged.
- **Audit log**: `vault audit enable file file_path=…` records every read. It
  is what answers "who read this secret".
- **Lab 83**: Passbolt, a team password manager.
