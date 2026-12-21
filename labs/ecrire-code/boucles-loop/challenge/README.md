# Three accounts requested, one already revoked

## The situation

HR sent the list: three accounts to create on **db1.lab**, each with its own
shell. Between the request and today, one of them was revoked — the person
never joined. The list still carries all three, with a flag saying which are
active, because that list is the source of truth and nobody is allowed to trim
it by hand. Your playbook must read the flag, not the length.

You write it from **control-node.lab**.

Your mission:

1. Iterate over the account list and create **only the ones flagged active**,
   each with the shell it asks for.
2. Make sure the revoked account **does not exist** on the host, even if an
   earlier run created it before the revocation.
3. Keep the console readable: forty accounts printed as raw dicts is a wall of
   noise — **label** each iteration by its name.
4. Write a recap file listing the active accounts, alphabetical and
   comma-separated, derived from that same list rather than retyped.

The full method is in the companion guide:
https://www.stephane-robert.info/en/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/

## 🎯 Challenge — Create 3 users, 2 of them active (`loop` + `when` + `loop_control`)

### ✅ Objective

Write `challenge/solution.yml` that, on **db1.lab**:

1. Iterates over a list of 3 users.
2. Creates **only** those that have `enabled: true` (filter via `when:` on
   the item).
3. **Removes** from the server those that have `enabled: false`: an earlier run
   left the `chal_bob` account behind.
4. Lays down a summary file `/tmp/loop-result.txt` listing the active
   users (comma-separated, alphabetical order).

### 🧩 Input data

```yaml
challenge_users:
  - { name: chal_alice, shell: /bin/bash, enabled: true }
  - { name: chal_bob, shell: /bin/zsh, enabled: false }
  - { name: chal_charlie, shell: /bin/bash, enabled: true }
```

Expected result:

- Users `chal_alice` and `chal_charlie` created.
- User `chal_bob` **absent**: the account exists at the start, your playbook removes it.
- `/tmp/loop-result.txt` contains `chal_alice,chal_charlie`.

### 🧩 Model of a conditional loop

```yaml
- name: Faire qqch sur certains items seulement
  ansible.builtin.<module>:
    param: "{{ item.???  }}"
  loop: "{{ ma_liste }}"
  loop_control:
    label: "{{ item.??? }}"   # affichage console plus lisible
  when: item.???              # filtre sur l'item courant
```

### 🧩 Skeleton

```yaml
---
- name: Challenge - loop + when + loop_control
  hosts: db1.lab
  become: true

  vars:
    challenge_users:
      # ... 3 users (cf. ci-dessus) ...

  tasks:
    - name: Remove the revoked users
      ansible.builtin.user:
        name: ???
        state: ???
        remove: true        # also removes the home directory
      loop: ???
      loop_control:
        label: ???
      when: ???

    - name: Créer les users actifs uniquement
      ansible.builtin.user:
        name: ???
        shell: ???
        state: present
      loop: ???
      loop_control:
        label: ???
      when: ???

    - name: Récapitulatif des users créés
      ansible.builtin.copy:
        dest: /tmp/loop-result.txt
        mode: "0644"
        content: "{{ challenge_users | selectattr(???) | map(attribute='???') | sort | join(',') }}\n"
```

> 💡 **`selectattr(...)` without a 2nd argument**: by default, `selectattr('attr')`
> keeps the elements where `attr` is **truthy** (equivalent to `if item.attr`).

**Traps**:

> - **`loop:`** is modern (Ansible 2.5+). Prefer it to
>   `with_items`. See lab 22 for the migration.
> - **`item`** is the default variable in a loop. To rename it:
>   `loop_control: { loop_var: user_data }`.
> - **`label:`** in `loop_control`: controls what is shown in the
>   Ansible output (`label: "{{ item.name }}"` instead of showing the whole
>   dict).
> - **`selectattr` returns a generator**. Chain `| list` if you
>   want `length` or to index (`[0]`).

### 🚀 Launch

```bash
ansible-playbook labs/ecrire-code/boucles-loop/challenge/solution.yml
```

🔍 Check:

```bash
ansible db1.lab -m ansible.builtin.command -a "id chal_alice chal_charlie"
ansible db1.lab -m ansible.builtin.command -a "id chal_bob" || echo "chal_bob absent (OK)"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/loop-result.txt"
```

### 🧪 Automated validation

```bash
dsoxlab check ecrire-code-boucles-loop
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-boucles-loop
```

Removes the 3 users, the summary file, and what the course exercises created.

### 💡 Going further

- **`with_items`**: older syntax, still valid. The Ansible documentation
  recommends `loop:` for most use cases (lab 22).
- **`loop_control: pause: 2`**: adds a delay between each iteration
  (useful to avoid overloading a third-party API).
- **`loop_control: extended: true`**: exposes `ansible_loop.index`,
  `ansible_loop.first`, `ansible_loop.last` (counter, first, last).
- **Lint**:

   ```bash
   ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml
   ```
