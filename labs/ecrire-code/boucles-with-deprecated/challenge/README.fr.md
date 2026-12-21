# Le playbook dont vous héritez a été écrit en 2016

## La situation

Vous reprenez un dépôt auquel personne n'a touché depuis des années. Il
marche. Mais il y a du `with_items` partout, un `with_dict` sur la table des
ports, et un `with_subelements` que personne n'ose lire à voix haute. Cette
syntaxe reste valide, et aucun outil ne vous obligera à la changer. L'équipe,
elle, écrit tout le reste avec `loop:` et veut une seule forme de boucle dans
ses playbooks.

Vous modernisez les itérations sur `db1.lab`, depuis **control-node.lab**.

Votre mission :

1. Réécrire l'itération sur liste simple avec **`loop:`**, le remplacement
   direct sur une liste sans sous-liste.
2. Migrer la table des ports : un dict ne s'itère **pas** directement. Le
   convertir en liste de paires et atteindre la clé comme la valeur.
3. Garder la console lisible : pour la table des ports, n'afficher que le nom
   du service à chaque tour, avec un `label`.
4. Faire passer `ansible-lint` sans erreur. Il ne vous dira rien des `with_*`,
   mais `dsoxlab check` refuse un `solution.yml` qui en contient encore.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-with-deprecated/

## 🎯 Challenge — Migrer des boucles `with_*` vers `loop:`

### ✅ Objectif

Écrire `challenge/solution.yml` qui sur **db1.lab** utilise **uniquement la
forme moderne `loop:`** (jamais `with_items:` ni `with_dict:`) pour deux
itérations différentes :

| Itération | Source | Sortie attendue |
| --- | --- | --- |
| Liste simple | `[apple, banana, cherry]` | 3 fichiers `/tmp/withitems-<fruit>.txt` |
| Dict (clé→valeur) | `{nginx: 80, redis: 6379}` | `/tmp/withdict-nginx.txt` (contenu `80`), `/tmp/withdict-redis.txt` (contenu `6379`) |

### 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-boucles-with-deprecated
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧩 Squelette

```yaml
---
- name: "Challenge - migration with_* vers loop:"
  hosts: db1.lab
  become: true

  vars:
    ports:
      nginx: 80
      redis: 6379

  tasks:
    - name: Itération sur liste simple (loop:)
      ansible.builtin.copy:
        dest: ???
        content: ???
        mode: "0644"
      loop:
        - apple
        - banana
        - cherry

    - name: Itération sur dict via dict2items
      ansible.builtin.copy:
        dest: ???
        content: ???
        mode: "0644"
      loop: ???
      loop_control:
        label: "{{ item.key }}"
```

> ⚠️ **Quote le `name:`** quand il contient `loop:` à la fin (sinon YAML le
> lit comme un mapping clé-valeur). D'où les guillemets dans le squelette.

**Pièges supplémentaires** :

> - **`with_items`** reste valide, mais la documentation d'Ansible recommande
>   **`loop:`** dans la plupart des cas (lab 21).
> - **`with_dict`** convertit un dict en liste de dicts `{key, value}`.
>   Migration vers `loop:` : `dict | dict2items` puis `item.key` /
>   `item.value`.
> - **`with_subelements`** : pour itérer sur une sous-liste de chaque dict.
>   Migration vers `loop:` : `subelements()` filter.
> - **Pas de double-loop** : `loop:` n'accepte qu'une dimension. Pour 2
>   dimensions, utiliser `subelements` ou `product` filter.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
```

🔍 Vérifiez :

```bash
ansible db1.lab -m ansible.builtin.command -a "ls /tmp/withitems-*.txt /tmp/withdict-*.txt"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/withdict-nginx.txt"
```

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-boucles-with-deprecated
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-boucles-with-deprecated
```

### 💡 Pour aller plus loin

- **`with_items` → `loop`** (avec `flatten(levels=1)` si la liste contient des listes) ; **`with_dict` → `loop: dict | dict2items`** ;
  **`with_subelements` → `subelements` filter**. La doc Ansible liste toutes
  les conversions [ici](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_loops.html#migrating-from-with-x-to-loop).
- **`loop_control: index_var: i`** : exposer l'index courant.
- **Lint** : `ansible-lint` contrôle le reste du playbook, pas la forme des boucles.

   ```bash
   ansible-lint labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
   ```
