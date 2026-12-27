# The template that crashed on a string it took for a list

## The situation

The generator worked for a year. Then someone passed a single value where the
template expected a list. Jinja iterated over it happily — character by
character — and produced a config with one line per letter. Nobody noticed
until the service refused to start. Another day, an optional variable was
simply absent and the run died mid-render. A template that trusts its input is
a template waiting for the day the input changes.

You make it **check before it acts**, on `db1.lab`, from **control-node.lab**.

Your mission:

1. Write conditional lines into `/tmp/tests-jinja.txt` that only render when
   their test actually passes.
2. Test **existence** and test **type**: a variable that is defined, a value
   that is really a dict, a value that is really a list.
3. Test the negative case too: an optional variable that was never defined must
   be **detected as undefined**, not crash the render.
4. Do not mix the two syntaxes: a filter goes after `|`, a test goes after
   `is`. Then keep the output clean with whitespace control.

The full method is in the companion guide:
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/tests-jinja/ (in French)

## 🎯 Challenge — Jinja2 tests in a conditional file

### ✅ Objective

Write `challenge/solution.yml` that, on **db1.lab**, drops `/tmp/tests-jinja.txt`
containing 4 lines, each produced by a different **Jinja2 test** (`is
defined`, `is mapping`, `is sequence`, `is undefined`).

### 🧩 Input data

```yaml
user: { name: alice, age: 30 }
config:
  app: nginx
  port: 80
ports: [80, 443, 8080]
# optional_var is intentionally not defined
```

### 🧩 Expected output

```text
user_defined=yes
config_mapping=yes
ports_sequence=yes
optional_undefined=yes
```

Each line appears **only if** its corresponding test returns true.

### 🧩 The 4 Jinja2 tests to use

| Test | True if… |
| --- | --- |
| `is defined` | the variable exists (as opposed to `is undefined`) |
| `is mapping` | the value is a dict (`{}`) |
| `is sequence` | the value is a list (`[]`), but also a string or a dictionary |
| `is undefined` | the variable was never defined |

> ⚠️ **Filter** vs **test** difference: **filters** go after `|`
> (`var | upper`), **tests** go after `is` (`var is defined`). Do not swap them.

### 🧩 Skeleton

```yaml
---
- name: Challenge - tests Jinja2
  hosts: db1.lab
  become: true

  vars:
    user: { name: alice, age: 30 }
    config:
      app: nginx
      port: 80
    ports: [80, 443, 8080]

  tasks:
    - name: Poser /tmp/tests-jinja.txt avec lignes conditionnelles
      ansible.builtin.copy:
        dest: ???
        mode: "0644"
        content: |
          {% if ??? %}user_defined=yes
          {% endif %}
          {%- if ??? %}config_mapping=yes
          {% endif %}
          {%- if ??? %}ports_sequence=yes
          {% endif %}
          {%- if ??? %}optional_undefined=yes
          {% endif %}
```

> 💡 **Whitespace control**: the `{%- ... %}` (with a leading dash) strip the
> whitespace before the tag. This is what avoids an empty line between each
> `{% if %}` … `{% endif %}`.

**Pitfalls**:

> - **Jinja tests**: `is defined`, `is mapping`, `is sequence`, `is
>   string`, `is number`, `is divisibleby(N)`, `is even/odd`.
> - **`is mapping`** matches a **dict** (not a list). `is sequence`
>   matches a list, but also a **string** and a **dictionary**. To
>   recognise only a list: `is sequence and is not string and is not
>   mapping`. `is iterable` is broader still.
> - **`is defined`** vs **`is none`**: `defined` = the variable exists.
>   `is not none` = it exists AND its value is not `null`.
> - **`is divisibleby`**: `42 is divisibleby(7)` → `true`. Useful for
>   selective iterations (every 5th element, etc.).

### 🚀 Launch

```bash
ansible-playbook labs/ecrire-code/tests-jinja/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/tests-jinja.txt"
```

### 🧪 Automated validation

```bash
pytest -v labs/ecrire-code/tests-jinja/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-tests-jinja
```

### 💡 Going further

- **Numeric tests**: `is even`, `is odd`, `is divisibleby(N)`.
- **Type tests**: `is iterable`, `is string`, `is integer`, `is float`,
  `is boolean`.
- **`is failed` / `is changed` / `is succeeded`** on a `register:` result,
  extremely useful in `when:`.
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/tests-jinja/challenge/solution.yml
   ```
