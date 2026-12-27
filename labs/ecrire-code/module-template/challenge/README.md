# Overwrite the config, lose the evidence

## The situation

The banner on **db1.lab** is generated from a template now, which is progress.
What is not progress: last week's run replaced it with a broken version, and
nobody could produce the previous one. It existed in exactly one place, the
file that had just been overwritten. On a banner, that costs an apology. On the
config of a service that will not restart, at 6 p.m. on a Friday, it costs the
evening.

You make the generation safe, from the root of the repository, on your
workstation.

Your mission:

1. Render `/etc/banner.txt` on `db1.lab` from a **Jinja2 template**, the header
   text coming from a variable rather than a literal.
2. Build the metadata block by **iterating over a dict**, so that adding a
   field later means editing data, not the template.
3. Set permissions explicitly, with the mode **in quotes**.

Tip: add `backup: true`, so that the next overwrite leaves a dated copy of the
old file. The tests do not check it, since there is nothing to back up on the
first run.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/module-template/ (in French)

## 🎯 Challenge — Module `template:` with `backup`

### ✅ Objective

Generate **`/etc/banner.txt`** on **db1.lab** from a template, with
**mode 0644**.

### 🧩 Files to create

#### 1) `challenge/templates/banner.txt.j2`

Must produce:

```text
====================
Bienvenue !
====================
Generated: 2026-04-25
Owner: ops-team
```

The course practised the same moves on another dictionary (exercise 4):
`.items()` yields each key and value pair, `capitalize` puts the first letter
in uppercase (`generated` becomes `Generated`).

Skeleton:

```jinja
====================
{{ ??? }}
====================
{% for ???, ??? in metadata.items() %}
{{ ??? | capitalize }}: {{ ??? }}
{% endfor %}
```

#### 2) `challenge/solution.yml`

Skeleton:

```yaml
---
- name: Challenge - module template avec backup
  hosts: db1.lab
  become: true

  vars:
    motd_text: "Bienvenue !"
    metadata:
      generated: "2026-04-25"
      owner: "ops-team"

  tasks:
    - name: Générer /etc/banner.txt depuis le template
      ansible.builtin.template:
        src: ???
        dest: ???
        mode: "0644"
        backup: true              # best practice (prod), not verified by the tests
```

### 🧩 Options to know on `template:`

| Option | Effect |
| --- | --- |
| `src:` | Path **relative to the playbook** or absolute. Convention: `templates/<name>.j2`. |
| `dest:` | Path **on the managed node**. |
| `mode: "0644"` | Unix permissions (as a string, not bare octal). |
| `backup: true` | Backs up the previous version as `<dest>.<timestamp>~` before overwriting. |
| `validate: 'cmd %s'` | Validates the syntax before writing (e.g. `nginx -t -c %s`). |
| `trim_blocks: true` | Removes the `\n` after `{% %}`. |
| `lstrip_blocks: true` | Removes the start-of-line spaces before `{% %}`. |

> 💡 **Traps**:
>
> - **`backup: true`** creates a backup `<dest>.<timestamp>~` before
>   overwriting. Advised for critical configs, **not verified by the
>   tests** (on the first run, nothing to save).
> - **`validate:`**: command to validate the file **before** writing it.
>   If it fails, the original file stays intact. Format:
>   `validate: 'sshd -t -f %s'` (the `%s` is replaced by a temporary
>   file).
> - **`lstrip_blocks`**: removes the spaces in front of a `{% %}` tag.
>   `trim_blocks` is already on by default in Ansible.
> - **`mode:` in quotes**: `mode: "0644"`. Without the leading zero, `644`
>   is read as a decimal number and the permissions set are wrong.

### 🚀 Run

```bash
ansible-playbook labs/ecrire-code/module-template/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /etc/banner.txt"
ansible db1.lab -m ansible.builtin.command -a "ls -la /etc/banner.txt*"
```

🔍 On the **2nd run after modifying** the template, you will see `/etc/banner.txt.<ts>~`
appear (proof of `backup: true`).

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-module-template
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-module-template
```

### 💡 Going further

- **`validate:`**: add `validate: 'echo %s'` to see Ansible pass the
  temporary file to the validation command. On an nginx.conf, it would be
  `nginx -t -c %s`. If the validation fails, the original file stays
  intact.
- **`force: false`**: prevents the overwrite if the file already exists
  (the opposite of the default).
