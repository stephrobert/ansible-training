# Lab 28 — Tests Jinja2 (`is defined`, `is mapping`, `is sequence`, `is match`)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo (cf.
> [README racine](../../../README.fr.md#installation) pour les détails).

## 🧠 Rappel

🔗 [**Tests Jinja2 Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/tests-jinja/)

Les **tests Jinja2** s'écrivent avec **`is`** et rendent un booléen :
`{{ var is defined }}`, `{{ var is mapping }}`, `{{ host is match('web') }}`. Un
**filtre** transforme une valeur, un test l'**interroge**.

Les tests les plus utiles :

| Test | Vrai si... |
|---|---|
| `is defined` / `is undefined` | la variable existe / n'existe pas |
| `is none` | la variable existe mais vaut `null` |
| `is string` | c'est un texte |
| `is mapping` | c'est un dictionnaire |
| `is sequence` | c'est une liste, **mais aussi un texte ou un dictionnaire** |
| `is iterable` | une boucle peut la parcourir, texte et dictionnaire compris |
| `is number` / `is integer` / `is float` | c'est un nombre |
| `is match` | le texte **commence** par le motif |
| `is search` / `is regex` | le motif apparaît **n'importe où** dans le texte |
| `is in [liste]` | la valeur figure dans la liste |
| `is divisibleby(n)` | divisible par `n` |
| `is even` / `is odd` | pair / impair |

Un test s'inverse avec `not` : `{{ var is not defined }}`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Tester** l'existence d'une variable (`is defined`, `is undefined`, `is none`).
2. **Vérifier** le type (`is string`, `is mapping`, `is sequence`).
3. **Tester** un motif avec `is match` (début du texte) et `is search` (n'importe où).
4. **Tester** l'appartenance à une liste (`is in`).
5. **Combiner** des tests dans un `when:`, un `assert` et un template.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
```

## 📚 Exercice 1 — `is defined`, `is undefined`, `is none`

Créez `labs/ecrire-code/tests-jinja/lab.yml`. Les variables déclarées ici servent
à tous les exercices :

```yaml
---
- name: Demo tests jinja2
  hosts: db1.lab
  gather_facts: false
  vars:
    explicit_var: "hello"
    null_var: null
    # implicit_var n'est volontairement pas definie
    config_dict: {host: db1, port: 5432}
    config_list: [a, b, c]
    config_string: "hello"
    config_int: 42
    hostname1: "web1.lab"
    hostname2: "db1.prod.example.com"
    log_line: "Connection from 192.168.1.42 on port 22"
    user_role: "admin"
    allowed_roles: [admin, manager, owner]
  tasks:
    - name: explicit_var is defined
      ansible.builtin.debug:
        msg: "{{ explicit_var is defined }}"

    - name: implicit_var is undefined
      ansible.builtin.debug:
        msg: "{{ implicit_var is undefined }}"

    - name: null_var existe meme si elle vaut null
      ansible.builtin.debug:
        msg: "defined : {{ null_var is defined }}, none : {{ null_var is none }}"
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/tests-jinja/lab.yml
```

🔍 **Observation** : les deux premières tâches affichent `"msg": true`. La
troisième affiche `defined : True, none : True` : `is defined` est vrai même
quand la variable vaut `null`. Pour exiger une vraie valeur, combinez les deux
tests :

```yaml
when: my_var is defined and my_var is not none
```

## 📚 Exercice 2 — Tests de type

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: Le dictionnaire
      ansible.builtin.debug:
        msg: "mapping : {{ config_dict is mapping }}, sequence : {{ config_dict is sequence }}"

    - name: Le texte
      ansible.builtin.debug:
        msg: "string : {{ config_string is string }}, sequence : {{ config_string is sequence }}"

    - name: Le nombre
      ansible.builtin.debug:
        msg: "integer : {{ config_int is integer }}, number : {{ config_int is number }}"
```

Relancez le playbook.

🔍 **Observation** : le dictionnaire et le texte répondent tous les deux
`sequence : True`. `is sequence` ne suffit donc pas à reconnaître une liste.

**À vous** : ajoutez une tâche `debug` qui affiche `config_list est une liste`
avec un `when:` qui n'accepte **que** les listes : combinez `is sequence`,
`is not string` et `is not mapping`. Remplacez ensuite `config_list` par
`config_dict`, puis par `config_string`, dans la condition : la tâche doit être
sautée les deux fois.

## 📚 Exercice 3 — Tester un motif

Avant de lancer, notez pour chaque ligne si vous attendez `True` ou `False`.
Ajoutez ensuite la tâche à la fin de `tasks:` :

```yaml
    - name: Tests de motif
      ansible.builtin.debug:
        msg:
          - "match web : {{ hostname1 is match('web') }}"
          - "match lab : {{ hostname1 is match('lab') }}"
          - "search lab : {{ hostname1 is search('lab') }}"
          - "search IP : {{ log_line is search('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"
          - "regex prod : {{ hostname2 is regex('\\.prod\\.') }}"
          - "match prod : {{ hostname2 is match('\\.prod\\.') }}"
```

Relancez le playbook.

🔍 **Observation** : `match web`, `search lab`, `search IP` et `regex prod`
valent `True`. `match lab` et `match prod` valent `False`.

- **`is match`** ne regarde que le **début** du texte : `web1.lab` commence par
  `web`, pas par `lab`. Le motif n'a pas besoin de couvrir tout le texte.
- **`is search`** et **`is regex`** cherchent le motif **n'importe où**.

Pour valider une valeur **entière**, entourez le motif de `^` et `$` :
`hostname1 is search('^web\\d+\\.lab$')`.

## 📚 Exercice 4 — `is in` (appartenance)

Ajoutez cette tâche à la fin de `tasks:` :

```yaml
    - name: Tester appartenance
      ansible.builtin.debug:
        msg: "{{ user_role is in allowed_roles }}"
```

Relancez : la tâche affiche `"msg": true`.

**À vous** : ajoutez une tâche `debug` qui affiche `Acces refuse`, et seulement
si `user_role` ne fait **pas** partie de `['readonly', 'guest']`. Utilisez
`is not in` dans le `when:`. Relancez avec `-e user_role=guest` : la tâche doit
être sautée.

`is in` est un test Jinja, `in` l'opérateur équivalent : `user_role in
allowed_roles` donne le même résultat.

## 📚 Exercice 5 — Combiner des tests dans un `when:`

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Valider la config app
      vars:
        app_config: {host: db1.lab, port: 8080}
      block:
        - name: Tache conditionnee multi-tests
          ansible.builtin.debug:
            msg: "Validation OK"
          when:
            - app_config is defined
            - app_config is mapping
            - app_config.port is defined
            - app_config.port is integer
            - app_config.port > 1024
            - app_config.port < 65535

        - name: Valider avec assert
          ansible.builtin.assert:
            that:
              - app_config is defined
              - app_config.port is integer
              - app_config.port > 1024
            fail_msg: "app_config.port doit etre un entier > 1024"
            success_msg: "Config valide"
```

Relancez le playbook.

🔍 **Observation** : la tâche affiche `Validation OK` et l'`assert` affiche
`Config valide`. Une **liste** sous `when:` vaut un `and` : la tâche ne tourne
que si toutes les conditions sont vraies. L'ordre compte : on teste l'existence
**avant** de lire la valeur.

**À vous** : passez `port` à `80` dans `app_config` et relancez. La première
tâche est sautée, et l'`assert` arrête le play avec son `fail_msg`. Remettez
`8080`.

## 📚 Exercice 6 — Des tests dans un template

Créez `labs/ecrire-code/tests-jinja/templates/conditional.j2` :

```jinja
{% if app_config is defined and app_config is mapping %}
[app]
{% if app_config.host is defined %}
host = {{ app_config.host }}
{% endif %}
{% if app_config.port is defined and app_config.port is integer %}
port = {{ app_config.port }}
{% endif %}
{% else %}
# Config app non definie
{% endif %}
```

Ajoutez ces deux tâches à la fin de `tasks:` :

```yaml
    - name: Rendre le template avec app_config
      vars:
        app_config: {host: db1.lab, port: 8080}
      ansible.builtin.template:
        src: templates/conditional.j2
        dest: /tmp/tests-jinja-app.conf
        mode: "0644"

    - name: Rendre le template sans app_config
      ansible.builtin.template:
        src: templates/conditional.j2
        dest: /tmp/tests-jinja-vide.conf
        mode: "0644"
```

Relancez, puis lisez les deux fichiers :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/tests-jinja-app.conf /tmp/tests-jinja-vide.conf"
```

🔍 **Observation** : le premier fichier contient la section `[app]` avec
`host = db1.lab` et `port = 8080`. Le second contient seulement
`# Config app non definie`. Le template ne produit une section que si les
variables existent et ont le bon type, au lieu d'échouer sur une variable
absente.

## 🔍 Observations à noter

- **Tests Jinja2** = `var is test`, rend un booléen.
- **`is defined` / `is undefined`** = existence de la variable.
- **`is none`** = la variable existe et vaut `null`.
- **`is string` / `is mapping`** = tests de type ; **`is sequence`** est aussi
  vrai pour un texte et un dictionnaire.
- **`is match`** regarde le début du texte, **`is search`** et **`is regex`**
  cherchent partout.
- **`is in [liste]`** = appartenance.
- **Liste sous `when:`** = `and` entre les éléments ; `assert` pour arrêter le
  play avec un message clair.

## 🤔 Questions de réflexion

1. Vous voulez tester si `app_config.tags` contient le tag `"production"`. Quel
   test (ou combinaison) utilisez-vous ?

2. Quelle est la différence entre `var is none` et `var | length == 0` pour une
   liste vide ?

3. Pourquoi `is match('lab')` est-il vrai pour `lab.example.com` et faux pour
   `web1.lab` ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **Tests personnalisés** : on peut écrire ses propres tests en Python dans
  `test_plugins/` (rare, utile pour des règles métier).
- **`type_debug`** : `{{ var | type_debug }}` affiche le type réel d'une
  variable, pratique quand un test de type surprend.
- **`assert:` + tests** : valider les entrées au début d'un play, pour échouer
  tôt avec un message clair.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/tests-jinja/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/tests-jinja/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/tests-jinja/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/tests-jinja-app.conf state=absent"
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/tests-jinja-vide.conf state=absent"
```
