# Le playbook dont vous héritez a été écrit en 2016

## La situation

Vous reprenez un dépôt auquel personne n'a touché depuis des années. Il
marche. Mais il y a du `with_items` partout et un `with_dict` sur la table
des ports. Cette syntaxe reste valide, et aucun outil ne vous obligera à la
changer. L'équipe, elle, écrit tout le reste avec `loop:` et veut une seule
forme de boucle dans ses playbooks.

Vous modernisez les itérations sur `db1.lab`, depuis **control-node.lab**.

Votre mission :

1. Réécrire l'itération sur liste simple avec **`loop:`**, le remplacement
   direct sur une liste sans sous-liste.
2. Migrer la table des ports : un dict ne s'itère **pas** directement. Le
   convertir en liste de paires et atteindre la clé comme la valeur.
3. Garder la console lisible : pour la table des ports, n'afficher que le nom
   du service à chaque tour, avec un `label`.
4. Ne laisser aucun `with_*` dans `solution.yml`. `ansible-lint` ne vous
   signalera rien sur ce point, mais `dsoxlab check` refuse une solution qui
   en contient encore.
5. Rejouer le playbook sans rien changer : le second passage affiche
   `changed=0`.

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

    - name: Itération sur la table des ports
      ansible.builtin.copy:
        dest: ???
        content: ???
        mode: "0644"
      loop: ???
      loop_control:
        label: ???
```

> ⚠️ **Quote le `name:`** quand il contient `loop:` à la fin (sinon YAML le
> lit comme un mapping clé-valeur). D'où les guillemets dans le squelette.

**Pièges supplémentaires** :

> - **`with_items`** reste valide, mais la documentation d'Ansible recommande
>   **`loop:`** dans la plupart des cas (lab `ecrire-code-boucles-loop`).
> - **`with_dict`** parcourt un dictionnaire, `loop:` veut une liste : revoyez
>   l'exercice 2 du cours.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
```

Relancez la même commande : le `PLAY RECAP` doit afficher `changed=0`.
`dsoxlab check` rejoue le playbook et refuse une solution qui change encore
quelque chose au second passage.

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

- **`with_items` → `loop`** (avec `flatten(levels=1)` si la liste contient des listes) ;
  **`with_subelements` → `subelements` filter**. La doc Ansible liste toutes
  les conversions [ici](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_loops.html#migrating-from-with-x-to-loop).
- **`loop_control: index_var: i`** : exposer l'index courant.
- **Lint** : `ansible-lint` contrôle le reste du playbook, pas la forme des boucles.

   ```bash
   ansible-lint labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
   ```
