# You need the vault password just to read a port number

## The situation

Onboarding hit a wall this week. A new colleague wanted to know which port the
web servers listen on. That value is public, uncontroversial, and locked inside
an encrypted `group_vars` file next to an admin token, so answering the question
required handing over the vault password. The team's config and the team's
secrets are living in the same file, and the secret is setting the access rules
for both.

Your mission, from the `labs/vault/playbooks-mixtes/` directory:

1. Split each `group_vars/<group>/` in two: the public configuration in clear
   text, the secrets in a **separate encrypted file** loaded from the same place.
2. Adopt a naming convention that makes a sensitive variable recognisable at a
   glance, without opening anything.
3. Confirm Ansible merges both files transparently at run time: prove on
   **web1.lab** that public values and decrypted secrets, coming from the `all`
   group and from the web group, all land in the same play.
4. Check the payoff: `main.yml` is readable, and diffs on it stay reviewable.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/playbooks-mixtes/ (in French)

## 🎯 Challenge — Mix `main.yml` (clear text) and `vault.yml` (encrypted) per group

### ✅ Objective

The `main.yml` files of the `all` and `webservers` groups are provided. From
`labs/vault/playbooks-mixtes/`, you write:

1. `inventory/group_vars/all/vault.yml`, with:

   ```yaml
   vault_backup_key: "bkp-lab80-7Hq2xZ"
   ```

2. `inventory/group_vars/webservers/vault.yml`, with:

   ```yaml
   vault_api_token: "tok_lab80_api_93fc"
   vault_tls_passphrase: "Tls-Lab80-Pass!"
   ```

3. Both files **encrypted as a whole** with your `.vault_password`
   (exercise 1 of the course).
4. `challenge/solution.yml`, a playbook on `webservers` that writes the proof
   below, without `vars_files`: the `group_vars` bring the values.

| Target | File produced | Expected content |
| --- | --- | --- |
| `web1.lab` | `/tmp/lab80-challenge.txt`, mode `0600` | `Role: web`, `Nginx port: 80`, `Backup key length: 16`, `API token length: 18`, `TLS passphrase length: 15` |

`Role` comes from `service_role` and `Nginx port` from `nginx_port`, both in
`group_vars/webservers/main.yml`. Read that file: `nginx_port` is built from a
variable of another group. The proof holds lengths only: no secret, and no part
of a secret.

### 🧩 Stuck?

```bash
dsoxlab hint vault-playbooks-mixtes
```

Hints are progressive and **cost points**: the first one points the way, the
last one unblocks you.

### 🚀 Launch

```bash
cd $ANSIBLE_TRAINING/labs/vault/playbooks-mixtes
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password challenge/solution.yml
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password challenge/solution.yml   # expect changed=0
```

### 🧪 Validation

```bash
dsoxlab check vault-playbooks-mixtes
```

The tests read the proof on web1.lab, check that it holds no secret, that both
`vault.yml` files start with `$ANSIBLE_VAULT;`, and that the second run changes
nothing.

### 🧹 Reset

```bash
dsoxlab clean vault-playbooks-mixtes
```

The reset removes the proof from web1.lab. Your files (`.vault_password`, the
`vault.yml` files, `challenge/solution.yml`) stay: Git ignores them.

### 💡 Going further

- **Two files, or encrypted values inside `main.yml`** (`!vault |`, lab 78):
  both work, but one `vault.yml` per group keeps `main.yml` fully readable.
- **Precedence**: `group_vars/webservers/` wins over `group_vars/all/` for the
  same variable.
