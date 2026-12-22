# Challenge: encrypt a secret with ansible-vault

## The situation

The team has to deliver an application's API key and database password. Both
values go in a variables file that will end up in the Git repository. It must
therefore be encrypted, and the automation must be able to read it back without
anyone typing a password.

## ✅ Mission

Everything happens in `labs/decouvrir/prise-en-main-cli/challenge/work/`. This
directory is created by `dsoxlab run decouvrir-prise-en-main-cli`, which puts
you in it, and Git ignores it.

1. **`.vault-pass`** holds a password of your choice. Its permissions are
   `0600`: read and write for you only.
2. **`vault-secret.yml`** is encrypted by `ansible-vault` with this password
   file. Once decrypted, it holds exactly these two keys:

   ```yaml
   api_key: cle-api-7f3a
   db_password: base-prod-42
   ```

3. **No clear-text copy** of these values remains in `work/`: no draft, no
   backup.

There is no script to write. The steps are those of exercises 6 and 7 of the
course.

## 🧩 Stuck?

```bash
dsoxlab hint decouvrir-prise-en-main-cli
```

Each hint costs points on the final score.

## 🧪 Validation

```bash
dsoxlab check decouvrir-prise-en-main-cli
```

The tests check four things: the `0600` permissions of `.vault-pass`, the Vault
header of `vault-secret.yml` with no readable value, the content returned by
`ansible-vault view --vault-password-file .vault-pass vault-secret.yml`, and the
absence of any clear-text copy in `work/`.

Run `check` inside the session opened by `run`, or after leaving it with
`exit`: `exit` closes the session without touching `work/`, and your two files
stay in place.

## 🧹 Start over

```bash
dsoxlab clean decouvrir-prise-en-main-cli
dsoxlab run decouvrir-prise-en-main-cli
```

`clean` deletes the `work/` directory, so `.vault-pass` and `vault-secret.yml`.
`run` creates it again, empty.

## 🚀 Going further

- Change the file's password with `ansible-vault rekey`, then check that the old
  password no longer opens it.
- Encrypt a copy with a label (`--vault-id`) and compare the first line of both
  files.
