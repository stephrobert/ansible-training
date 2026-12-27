# Lab 19 — Filtres Jinja2 essentiels (`default`, `combine`, `selectattr`, `map`)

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

🔗 [**Filtres Jinja2 essentiels Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/filtres-jinja-essentiels/)

Les filtres Jinja2 transforment une valeur via la syntaxe **`{{ valeur | filtre }}`**.
Ansible fournit les filtres standard de Jinja2 et y ajoute les siens. Ceux du
tableau couvrent l'essentiel de l'usage quotidien :

| Catégorie | Filtres |
|---|---|
| Sécurité | `default`, `mandatory` |
| Strings | `upper`, `lower`, `title`, `regex_replace`, `replace`, `trim` |
| Listes | `unique`, `union`, `difference`, `intersect`, `length`, `sort` |
| Dicts | `dict2items`, `items2dict`, `combine` |
| Filtrage | `selectattr`, `rejectattr`, `map`, `select`, `reject` |
| Sérialisation | `to_json`, `to_yaml`, `to_nice_yaml`, `from_json`, `from_yaml` |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Appliquer** `default()` pour gérer les variables absentes ou vides.
2. **Manipuler** des listes (unique, union, difference, sort).
3. **Filtrer** une liste de dicts avec `selectattr` + `map(attribute=...)`.
4. **Fusionner** deux dicts avec `combine` (avec ou sans `recursive`).
5. **Sérialiser** une variable en JSON/YAML pour debug ou export.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
```

## 📚 Exercice 1 — `default()` (gérer l'absence)

Créez `labs/ecrire-code/filtres-jinja-essentiels/lab.yml` :

```yaml
---
- name: Demo filtres essentiels
  hosts: db1.lab
  gather_facts: false
  vars:
    explicit_value: "defini"
    empty_value: ""
    # undefined_value n'est volontairement pas definie
  tasks:
    - name: default sur une variable absente
      ansible.builtin.debug:
        msg: "{{ undefined_value | default('absent') }}"

    - name: default sur une variable vide
      ansible.builtin.debug:
        msg: "{{ empty_value | default('absent') }}"

    - name: default sur une variable vide, avec true
      ansible.builtin.debug:
        msg: "{{ empty_value | default('absent', true) }}"

    - name: mandatory sur une variable absente
      ansible.builtin.debug:
        msg: "{{ undefined_value | mandatory }}"
      ignore_errors: true
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/filtres-jinja-essentiels/lab.yml
```

🔍 **Observation** :

- `default('absent')` sur une variable **absente** affiche `absent`.
- `default('absent')` sur une variable **vide** (`""`) affiche un texte vide :
  la variable existe, `default` ne la remplace pas.
- `default('absent', true)` affiche `absent` : avec `true`, une valeur vide
  compte comme absente.
- `mandatory` fait échouer la tâche sur `Mandatory variable 'undefined_value'
  not defined`. On s'en sert en début de play pour exiger une variable.
  `ignore_errors: true` laisse le play continuer pour la suite du lab.

## 📚 Exercice 2 — Filtres sur les listes

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo listes
      vars:
        fruits: [pomme, banane, cerise, banane, fraise]
        legumes: [carotte, salade, banane]
      block:
        - name: unique
          ansible.builtin.debug:
            msg: "{{ fruits | unique }}"

        - name: union
          ansible.builtin.debug:
            msg: "{{ fruits | union(legumes) }}"

        - name: difference (fruits qui ne sont pas des legumes)
          ansible.builtin.debug:
            msg: "{{ fruits | difference(legumes) }}"

        - name: intersect (commun aux deux)
          ansible.builtin.debug:
            msg: "{{ fruits | intersect(legumes) }}"

        - name: length
          ansible.builtin.debug:
            msg: "Nombre : {{ fruits | length }}"
```

Relancez le playbook.

🔍 **Observation** :

- `unique` rend `[pomme, banane, cerise, fraise]` : le second `banane` disparaît.
- `union` rend les six éléments des deux listes, sans doublon, mais **dans un
  ordre qui peut changer d'une exécution à l'autre**. Relancez pour le voir.
- `difference` rend `[pomme, cerise, fraise]`, `intersect` rend `[banane]`.
- `length` compte les éléments, doublons compris : `5`.

**À vous** : modifiez la tâche `union` pour qu'elle rende toujours la même
liste, triée par ordre alphabétique. Ajoutez le filtre qui trie.

## 📚 Exercice 3 — Filtres sur les listes de dicts (`selectattr` + `map`)

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo filtres listes de dicts
      vars:
        users:
          - { name: alice, role: admin, enabled: true }
          - { name: bob, role: user, enabled: true }
          - { name: charlie, role: admin, enabled: false }
          - { name: dave, role: user, enabled: true }
      block:
        - name: selectattr, admins seulement
          ansible.builtin.debug:
            msg: "{{ users | selectattr('role', 'equalto', 'admin') | list }}"

        - name: selectattr et map, noms des admins
          ansible.builtin.debug:
            msg: "{{ users | selectattr('role', 'equalto', 'admin') | map(attribute='name') | list }}"
```

Relancez le playbook.

🔍 **Observation** : la première tâche rend les deux dictionnaires d'alice et
charlie, la seconde seulement leurs noms, `[alice, charlie]`. `selectattr`
garde les éléments dont le champ passe le test, `map(attribute='name')` prend
un champ dans chacun. `rejectattr` fait l'inverse de `selectattr`.
`selectattr('enabled')`, sans second argument, garde les éléments dont le
champ est vrai.

**À vous** : ajoutez une tâche qui affiche les noms des admins **actifs**
seulement. Enchaînez deux `selectattr` avant `map`. Le résultat attendu est
`[alice]`.

## 📚 Exercice 4 — Filtres sur les dicts (`combine`, `dict2items`)

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo filtres dicts
      vars:
        base_config:
          host: db1.lab
          port: 5432
          pool_size: 10
        overrides:
          port: 6432
          timeout: 30
      block:
        - name: combine, overrides gagne
          ansible.builtin.debug:
            msg: "{{ base_config | combine(overrides) }}"

        - name: dict2items, convertir en liste pour boucler
          ansible.builtin.debug:
            msg: "{{ base_config | dict2items }}"

        - name: items2dict, l inverse apres filtrage
          ansible.builtin.debug:
            msg: "{{ base_config | dict2items | rejectattr('key', 'equalto', 'pool_size') | items2dict }}"
```

Relancez le playbook.

🔍 **Observation** : `combine` rend `{host: db1.lab, port: 6432, pool_size: 10,
timeout: 30}` : la valeur de droite gagne pour `port`, les autres clés
s'ajoutent. `dict2items` rend une liste de `{key: ..., value: ...}`, et
`items2dict` reconstruit le dictionnaire, ici sans `pool_size`.

Ajoutez maintenant ce bloc, avec des dictionnaires imbriqués :

```yaml
    - name: combine sur des dicts imbriques
      vars:
        base:
          app:
            name: myapp
            config:
              host: localhost
              port: 80
        override:
          app:
            config:
              port: 8080
      block:
        - name: Sans recursive
          ansible.builtin.debug:
            msg: "{{ base | combine(override) }}"

        - name: Avec recursive
          ansible.builtin.debug:
            msg: "{{ base | combine(override, recursive=true) }}"
```

Relancez le playbook.

🔍 **Observation** :

- Sans `recursive`, la fusion s'arrête au premier niveau : la clé `app` de
  droite **remplace en entier** celle de gauche. Le résultat est
  `{app: {config: {port: 8080}}}` : `app.name` et `app.config.host` sont perdus.
- Avec `recursive=true`, la fusion descend dans les sous-dictionnaires : on
  garde `name: myapp` et `host: localhost`, et seul `port` passe à `8080`.

## 📚 Exercice 5 — Sérialisation (`to_json`, `to_nice_yaml`, `from_json`)

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo serialisation
      vars:
        config:
          app: myapp
          ports: [80, 443]
          env: prod
        json_string: '{"version": "1.0", "tags": ["v1", "stable"]}'
      block:
        - name: to_json (compact)
          ansible.builtin.debug:
            msg: "{{ config | to_json }}"

        - name: to_nice_yaml (lisible)
          ansible.builtin.debug:
            msg: "{{ config | to_nice_yaml }}"

        - name: from_json, lire un JSON
          ansible.builtin.debug:
            msg: "Version : {{ (json_string | from_json).version }}"
```

Relancez le playbook.

🔍 **Observation** : `to_json` rend le dictionnaire sur une seule ligne,
`to_nice_yaml` le rend en YAML indenté, sous forme de texte. `from_json` fait
l'inverse : il transforme un texte JSON en structure, dont on lit ensuite une
clé (`Version : 1.0`). On s'en sert pour lire la sortie d'un `command:` qui
affiche du JSON, ou pour écrire un fichier de configuration.

## 📚 Exercice 6 — Le piège : `default('')` au lieu de `default(omit)`

Ajoutez ces deux tâches à la fin de `tasks:` :

```yaml
    - name: Owner vide
      become: true
      ansible.builtin.copy:
        content: "test\n"
        dest: /tmp/filtres-owner.txt
        owner: "{{ file_owner | default('') }}"
        mode: "0644"
      ignore_errors: true

    - name: Owner omis
      become: true
      ansible.builtin.copy:
        content: "test\n"
        dest: /tmp/filtres-omit.txt
        owner: "{{ file_owner | default(omit) }}"
        mode: "{{ file_mode | default('0644') }}"
```

Relancez le playbook.

🔍 **Observation** :

- La première tâche échoue sur `chown failed: failed to look up user` : avec
  `default('')`, le module reçoit `owner: ""` et cherche un utilisateur sans nom.
- La seconde réussit. Avec `default(omit)`, Ansible fait comme si le paramètre
  `owner:` n'était **pas écrit** : le module garde son comportement habituel.
- `mode: "{{ file_mode | default('0644') }}"` donne `0644` quand `file_mode` est
  absent.

**À vous** : relancez avec `-e file_owner=nobody`. La seconde tâche passe alors
le fichier à `nobody` : vérifiez-le avec
`ansible db1.lab -m ansible.builtin.command -a "ls -l /tmp/filtres-omit.txt"`.

## 🔍 Observations à noter

- **`default(valeur, true)`** : avec `true`, une valeur vide compte comme absente.
- **`mandatory`** : fait échouer la tâche si la variable est absente.
- **`union`** ne garde pas l'ordre : ajoutez `sort` pour un résultat stable.
- **`selectattr` + `map(attribute=...)`** = la combinaison courante sur une liste de dicts.
- **`combine`** fusionne au premier niveau ; **`recursive=true`** descend dans les sous-dicts.
- **`default(omit)`** = ne pas passer le paramètre, plutôt que lui passer un texte vide.
- **`to_nice_yaml`** = afficher une variable sous une forme lisible.

## 🤔 Questions de réflexion

1. Vous voulez extraire les **emails** des utilisateurs admin d'une liste de dicts
   `users: [{name, role, email}]`. Quel pipeline de filtres ?

2. Vous fusionnez `defaults: {a: 1, b: 2}` avec `overrides: {b: 99, c: 3}`. Sans
   `recursive=True`, le résultat est `{a: 1, b: 99, c: 3}`. Quand `recursive=True`
   change-t-il quelque chose ?

3. `lookup('file', 'config.json') | from_json` vs `lookup('file', 'config.yml') |
   from_yaml` — quelle est la différence avec un simple `vars_files: - config.yml` ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`json_query`** : équivalent de `jq` côté Ansible — pour des extractions complexes
  type `data.items[?status=='active'].id`. Voir lab 27 (filtres avancés).
- **`regex_replace`** : substitution par regex — `{{ 'web1.lab' | regex_replace('\\..*$', '') }}` → `web1`.
- **`b64encode` / `b64decode`** : pour préparer un secret à passer dans un header HTTP
  ou stocker dans un manifest Kubernetes.
- **`ansible.utils.ipaddr`** : manipuler des adresses IP et des réseaux —
  `{{ '192.168.1.0/24' | ansible.utils.ipaddr('first_usable') }}` → `192.168.1.1`.
- **Pattern `var | trim`** : éliminer les espaces / `\n` accidentels — TOUT capture
  de `register: r.stdout` devrait passer par `| trim`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/filtres-jinja-essentiels/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/filtres-jinja-essentiels/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/filtres-jinja-essentiels/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/filtres-owner.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/filtres-omit.txt state=absent"
```
