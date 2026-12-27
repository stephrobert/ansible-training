# Lab 20 — Conditions `when:`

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

🔗 [**Conditions Ansible : when, opérateurs, multi-conditions**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/conditions-when/)

`when:` filtre l'exécution d'une tâche selon une **expression Jinja2 qui rend un
booléen**. Sans condition, la tâche tourne sur tous les hôtes ciblés. Avec
`when:`, elle ne tourne que sur ceux où l'expression vaut `true`. On s'en sert
pour un parc qui mélange les distributions, pour une option activée sur demande,
ou pour sauter une tâche déjà faite. On écrit l'expression **sans `{{ }}`** :
`when:` est déjà une expression Jinja2.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Conditionner** une tâche sur un fact (`ansible_facts['os_family']`, version de l'OS).
2. **Combiner** plusieurs conditions avec `and`, `or` et des parenthèses.
3. **Tester** la définition d'une variable (`is defined`, `is not defined`).
4. **Tester** le type d'une valeur (`is string`, `is mapping`, `is sequence`).
5. **Corriger** un `when:` qui échoue parce qu'il reçoit du texte au lieu d'un booléen.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible all -m ping
ansible webservers:dbservers -b -m ansible.builtin.shell -a "rm -f /tmp/when-*.txt"
```

`webservers:dbservers` désigne les deux groupes à la fois : web1, web2 et db1.

## 📚 Exercice 1 — Condition simple sur un fact

Créez `labs/ecrire-code/conditions-when/lab.yml` :

```yaml
---
- name: Demo when sur fact OS
  hosts: webservers:dbservers
  become: true
  gather_facts: true
  tasks:
    - name: Tache famille RedHat uniquement
      ansible.builtin.copy:
        content: "Famille redhat\n"
        dest: /tmp/when-redhat.txt
        mode: "0644"
      when: ansible_facts['os_family'] == "RedHat"

    - name: Tache famille Debian uniquement
      ansible.builtin.copy:
        content: "Famille debian\n"
        dest: /tmp/when-debian.txt
        mode: "0644"
      when: ansible_facts['os_family'] == "Debian"
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml
```

🔍 **Observation** : les trois machines sont des AlmaLinux 9, de la famille
RedHat. La première tâche affiche `changed` sur chacune, la seconde affiche
`skipping`. Une tâche sautée n'est pas une erreur : le play continue. Sur une
Debian, ce serait l'inverse.

Les facts ne sont disponibles que si `gather_facts: true` : avec `false`, la
variable `ansible_facts['os_family']` n'existe pas et la tâche échoue.

**Pas de `{{ }}` dans `when:`** :

```yaml
when: ansible_facts['os_family'] == "RedHat"            # ✅
when: "{{ ansible_facts['os_family'] == 'RedHat' }}"    # ❌ accolades de trop
```

## 📚 Exercice 2 — Combiner avec `and`, `or`

**À vous** : ajoutez à la fin de la liste `tasks:` de `lab.yml` une tâche
`ansible.builtin.copy` qui écrit `/tmp/when-and.txt`, seulement si **les deux**
conditions sont vraies :

- la distribution (`ansible_facts['distribution']`) vaut `AlmaLinux` ;
- la version majeure (`ansible_facts['distribution_major_version']`) est au
  moins 9.

Écrivez les deux conditions en liste sous `when:`. La version majeure est un
texte (`"9"`) : convertissez-la avec `| int` avant de la comparer à un nombre.

Ajoutez ensuite cette tâche, qui utilise `or` :

```yaml
    - name: RHEL ou AlmaLinux
      ansible.builtin.copy:
        content: "RHEL ou AlmaLinux\n"
        dest: /tmp/when-or.txt
        mode: "0644"
      when: ansible_facts['distribution'] == "RedHat" or ansible_facts['distribution'] == "AlmaLinux"
```

Relancez le playbook.

🔍 **Observation** : `/tmp/when-and.txt` et `/tmp/when-or.txt` sont créés sur
les trois machines. Une **liste sous `when:`** vaut un `and` entre ses
éléments. Pour un `or`, on écrit l'opérateur dans l'expression.

Quand on mélange les deux, des parenthèses fixent l'ordre :

```yaml
when: (ansible_facts['os_family'] == "RedHat" and ansible_facts['distribution_major_version'] | int >= 9) or
      (ansible_facts['os_family'] == "Debian" and ansible_facts['distribution_major_version'] | int >= 12)
```

## 📚 Exercice 3 — Tester la définition d'une variable

Ajoutez ces deux tâches à la fin de `tasks:` :

```yaml
    - name: Tache si optional_var defini
      ansible.builtin.copy:
        content: "Variable optional_var = {{ optional_var }}\n"
        dest: /tmp/when-defined.txt
        mode: "0644"
      when: optional_var is defined

    - name: Tache si optional_var absent
      ansible.builtin.copy:
        content: "optional_var n est pas defini\n"
        dest: /tmp/when-undefined.txt
        mode: "0644"
      when: optional_var is not defined
```

**Lancez d'abord sans la variable** :

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml
```

🔍 **Observation** : seule la seconde tâche tourne. `/tmp/when-undefined.txt`
est créé, la tâche de `/tmp/when-defined.txt` affiche `skipping`.

**Relancez avec la variable** :

```bash
ansible-playbook labs/ecrire-code/conditions-when/lab.yml \
  --extra-vars "optional_var=hello"
```

🔍 **Observation** : c'est l'inverse, `/tmp/when-defined.txt` est créé.

## 📚 Exercice 4 — Tester le type d'une valeur

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Tester le type de variable
      vars:
        config_dict: {host: db1, port: 5432}
        config_list: [a, b, c]
        config_string: "hello"
      block:
        - name: Le dictionnaire passe-t-il is sequence ?
          ansible.builtin.debug:
            msg: "config_dict is sequence = {{ config_dict is sequence }}"

        - name: Le texte passe-t-il is sequence ?
          ansible.builtin.debug:
            msg: "config_string is sequence = {{ config_string is sequence }}"
```

Relancez le playbook.

🔍 **Observation** : les deux messages affichent `True`. `is sequence` accepte
une liste, mais **aussi un texte et un dictionnaire**. `is string` et
`is mapping` sont plus précis.

**À vous** : ajoutez dans le même `block:` une tâche `debug` qui affiche
`config_list est une liste`, et dont le `when:` n'accepte **que** les listes.
Combinez `is sequence` avec `is not string` et `is not mapping`. Vérifiez qu'en
remplaçant `config_list` par `config_dict` dans la condition, la tâche est
sautée.

Le même test sert à accepter un nom seul ou une liste de noms :

```yaml
loop: "{{ [packages] if packages is string else packages }}"
```

Avec `packages: nginx`, la boucle tourne une fois sur `nginx`. Avec
`packages: [nginx, redis]`, elle tourne deux fois.

## 📚 Exercice 5 — Conditionner une boucle

Ajoutez cette tâche à la fin de `tasks:` :

```yaml
    - name: Services actives seulement
      ansible.builtin.debug:
        msg: "Service {{ item.name }} sur port {{ item.port }}"
      loop:
        - { name: nginx, port: 80, enabled: true }
        - { name: redis, port: 6379, enabled: false }
        - { name: postgresql, port: 5432, enabled: true }
      when: item.enabled
```

Relancez le playbook.

🔍 **Observation** : dans une boucle, `when:` est évalué **pour chaque élément**.
nginx et postgresql s'affichent, redis affiche `skipping`. On combine sans
difficulté une condition sur l'élément et une condition sur un fact :

```yaml
      when:
        - item.enabled
        - ansible_facts['os_family'] == "RedHat"
```

## 📚 Exercice 6 — Le piège : du texte au lieu d'un booléen

Créez `labs/ecrire-code/conditions-when/piege.yml` :

```yaml
---
- name: Le piege du texte dans when
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Tache conditionnee par app_enabled
      ansible.builtin.debug:
        msg: "app_enabled vaut {{ app_enabled }}"
      when: app_enabled
```

**Lancez-le en passant `false` en ligne de commande** :

```bash
ansible-playbook labs/ecrire-code/conditions-when/piege.yml -e app_enabled=false
```

🔍 **Observation** : la tâche échoue avec ce message :

```text
Conditional result (True) was derived from value of type 'str' at "<CLI option '-e'>". Conditionals must have a boolean result.
```

Écrite en `clé=valeur`, une variable passée par `-e` arrive **toujours comme du
texte**, ici `"false"`. Une condition doit rendre un vrai booléen : Ansible
refuse le texte et arrête la tâche.

**À vous** : corrigez la condition avec le filtre `bool`, puis relancez deux
fois, avec `-e app_enabled=false` puis avec `-e app_enabled=yes`. La première
fois la tâche est sautée, la seconde elle affiche son message. `| bool`
convertit `"true"`, `"yes"` et `"1"` en vrai, `"false"`, `"no"` et `"0"` en faux.

L'autre correction passe un vrai booléen en JSON, sans toucher à la condition :

```bash
ansible-playbook labs/ecrire-code/conditions-when/piege.yml -e '{"app_enabled": false}'
```

Relancez enfin sans aucun `-e` : la tâche échoue sur `'app_enabled' is
undefined`. Pour une variable qui peut manquer, testez d'abord
`app_enabled is defined`, ou donnez-lui une valeur par défaut avec
`app_enabled | default(false) | bool`.

## 🔍 Observations à noter

- **`when:`** = expression Jinja2 **sans `{{ }}`**, qui doit rendre un booléen.
- **Liste sous `when:`** = `and` entre les éléments.
- **`is defined` / `is not defined`** = tester l'existence d'une variable.
- **`is string` / `is mapping`** = tester le type ; **`is sequence`** accepte
  aussi un texte et un dictionnaire.
- **`when: var | bool`** = convertir le texte reçu de `-e` en booléen.
- **`when:` dans un `loop:`** = filtre par élément, pas par tâche.

## 🤔 Questions de réflexion

1. Vous avez un playbook qui doit tourner sur **RHEL 9+** **OU** **Debian 12+**.
   Comment écrivez-vous le `when:` (combinaison `and` / `or` / parenthèses) ?

2. `when: my_dict.field is defined` retourne **vrai** même quand `my_dict.field`
   est `null`. Quelle est la différence entre "défini" et "non null" ?

3. Pourquoi `--extra-vars "app_enabled=false"` fait-il **échouer** une tâche
   conditionnée par `when: app_enabled` ? Quelles sont les deux corrections ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`when:` sur un block** : applique la condition à toutes les tâches du block,
  au lieu de la répéter sur chacune.
- **`failed_when:` + `when:`** : combiner pour fabriquer une logique d'audit
  (ex : échouer si un fichier obligatoire est absent, et seulement sur RHEL 9+).
- **`is search` / `is match`** : tester une expression régulière sur un texte.
  `is search` cherche partout, `is match` seulement au début.
  `when: ansible_facts['kernel'] is search('el9')`.
- **Pattern `vars_prompt:` + `when:`** : conditionner sur une réponse interactive
  (rare, utile pour des plays ponctuels).

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de vos playbooks avec
**`ansible-lint`** :

```bash
# Lint de vos fichiers de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/conditions-when/lab.yml labs/ecrire-code/conditions-when/piege.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/conditions-when/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/conditions-when/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

Retirez les fichiers posés par le cours :

```bash
ansible webservers:dbservers -b -m ansible.builtin.shell -a "rm -f /tmp/when-*.txt"
```
