# Lab 21 — Boucles `loop:` (`loop_control`, `dict2items`)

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
> [README racine](../../../README.md#-démarrage-rapide) pour les détails).

## 🧠 Rappel

🔗 [**Boucles Ansible : loop, loop_control, dict2items**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/)

`loop:` est la directive moderne (Ansible 2.5+) pour répéter une tâche sur une **liste**
ou un **dict** (via `dict2items`). Elle remplace les anciennes formes `with_items:`,
`with_dict:`, `with_*` (lab 22). `loop_control:` permet d'ajuster l'affichage
(`label`), la pause (`pause`), l'index (`index_var`), et la variable de boucle
(`loop_var`). C'est la base de tout playbook qui crée plusieurs ressources :
utilisateurs, paquets, services, fichiers.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Boucler** sur une liste simple et une liste de dicts.
2. **Utiliser** `loop_control: label:` pour rendre la sortie console lisible.
3. **Créer** ou **supprimer** une ressource selon un drapeau de la liste.
4. **Résumer** une liste avec `selectattr`, `map`, `sort` et `join`.
5. **Boucler** sur un dict via `dict2items`.
6. **Récupérer** l'index avec `loop_control: index_var:`.
7. **Diagnostiquer** un cas où `item` est ambigu (boucle imbriquée).

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
```

## 📚 Exercice 1 — Boucle simple sur liste de strings

Créez `lab.yml` :

```yaml
---
- name: Demo loop simple
  hosts: db1.lab
  become: true
  vars:
    fruits: [pomme, banane, cerise]
  tasks:
    - name: Creer un fichier par fruit
      ansible.builtin.copy:
        content: "Fruit : {{ item }}\n"
        dest: "/tmp/loop-fruit-{{ item }}.txt"
        mode: "0644"
      loop: "{{ fruits }}"
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/boucles-loop/lab.yml
```

🔍 **Observation** : 3 itérations, 3 fichiers créés. La sortie console affiche
`[item=pomme]`, `[item=banane]`, `[item=cerise]` — pour cette structure simple,
c'est lisible. Sur des dicts, on aura besoin de `loop_control: label:`.

## 📚 Exercice 2 — Liste de dicts, `label` et `when`

Chaque élément de la liste peut porter plusieurs champs. Remplacez le contenu de
`lab.yml` :

```yaml
---
- name: Tenir les groupes à jour
  hosts: db1.lab
  become: true
  vars:
    groupes:
      - { nom: atelier_compta, gid: 4101, actif: true }
      - { nom: atelier_stages, gid: 4102, actif: true }
      - { nom: atelier_ventes, gid: 4103, actif: false }
  tasks:
    - name: Créer les groupes
      ansible.builtin.group:
        name: "{{ item.nom }}"
        gid: "{{ item.gid }}"
        state: present
      loop: "{{ groupes }}"
```

**Lancez** le playbook, comme à l'exercice 1. Les trois groupes sont créés, et chaque ligne
affiche le dict entier :

```text
changed: [db1.lab] => (item={'nom': 'atelier_compta', 'gid': 4101, 'actif': True})
```

**À vous.** Ajoutez deux réglages à la tâche, au même niveau que `loop:` :

1. un `loop_control:` avec un `label:` qui n'affiche que le nom du groupe ;
2. un `when:` qui ne garde que les groupes dont `actif` est vrai.

Avant de relancer, répondez : le groupe `atelier_ventes` va-t-il disparaître de
db1.lab ?

```text
ok: [db1.lab] => (item=atelier_compta)
ok: [db1.lab] => (item=atelier_stages)
skipping: [db1.lab] => (item=atelier_ventes)
```

Vérifiez sur la machine :

```bash
ansible db1.lab -m ansible.builtin.command -a "getent group atelier_ventes"
```

🔍 **Observation** : le groupe `atelier_ventes` est **toujours là**. Avec
`when:`, Ansible saute l'élément : il ne crée rien, mais ne supprime rien non
plus.

## 📚 Exercice 3 — Supprimer ce qui n'est plus actif

Pour retirer un groupe, il faut une tâche qui demande son absence.

**À vous.** Ajoutez une seconde tâche à `lab.yml`. Elle parcourt la même liste
et utilise le même module, avec deux différences :

- `state: absent` (le `gid:` devient inutile) ;
- une condition inversée : `when: not item.actif`.

Relancez. La seconde tâche doit donner :

```text
skipping: [db1.lab] => (item=atelier_compta)
skipping: [db1.lab] => (item=atelier_stages)
changed: [db1.lab] => (item=atelier_ventes)
```

La commande `getent` de l'exercice 2 échoue maintenant : le groupe n'existe
plus. Relancez encore une fois le playbook : plus rien ne change.

🔍 **Observation** : la liste décide de tout. Pour retirer un autre groupe, vous
passez son `actif` à `false`, sans toucher aux tâches. N'écrivez jamais le nom
du groupe à supprimer dans la tâche : il faudrait alors la modifier à chaque
départ.

## 📚 Exercice 4 — Résumer une liste avec des filtres

Un filtre transforme une valeur. Plusieurs filtres se suivent avec `|`, chacun
reçoit le résultat du précédent. Remplacez le contenu de `lab.yml` :

```yaml
---
- name: Résumer une liste
  hosts: db1.lab
  gather_facts: false
  vars:
    equipe:
      - { prenom: zoe, present: true }
      - { prenom: marc, present: false }
      - { prenom: lea, present: true }
  tasks:
    - name: Afficher le résumé
      ansible.builtin.debug:
        msg: "{{ equipe | selectattr('present') | list }}"
```

Lancez : il reste deux éléments, `zoe` et `lea`, avec tous leurs champs.

**À vous.** Ajoutez les filtres un par un, et relancez à chaque fois :

| Filtre à ajouter à la suite | Ce qu'il fait | Résultat |
| --- | --- | --- |
| `selectattr('present')` | garde les éléments où `present` est vrai | deux dicts |
| `map(attribute='prenom')` | ne garde que le champ `prenom` | `zoe`, `lea` |
| `sort` | trie | `lea`, `zoe` |
| `join(' + ')` | assemble en une seule chaîne | `lea + zoe` |

Ajoutez chaque filtre à la place du `| list` final, qui ne sert plus dès que
`sort` ou `join` termine la suite.

🔍 **Observation** : `rejectattr('present')` fait l'inverse de `selectattr`. Essayez-le :
il ne reste que `marc`.

## 📚 Exercice 5 — Boucler sur un dict avec `dict2items`

`loop:` veut une **liste**. Pour boucler sur un **dict**, on utilise le filtre
`dict2items` qui convertit `{a: 1, b: 2}` en `[{key: a, value: 1}, {key: b, value: 2}]`.

```yaml
- name: Demo loop sur dict
  hosts: db1.lab
  become: true
  vars:
    ports:
      nginx: 80
      redis: 6379
      postgresql: 5432
  tasks:
    - name: Creer un fichier par service / port
      ansible.builtin.copy:
        content: "{{ item.key }} ecoute sur le port {{ item.value }}\n"
        dest: "/tmp/loop-port-{{ item.key }}.txt"
        mode: "0644"
      loop: "{{ ports | dict2items }}"
      loop_control:
        label: "{{ item.key }}={{ item.value }}"
```

🔍 **Observation** : `item.key` = `nginx/redis/postgresql`, `item.value` = `80/6379/5432`.
Le `label:` affiche `(item=nginx=80)`.

**À vous.** Retirez `| dict2items` et relancez. Ansible refuse le dict et le dit
dans son message : `it requires a list`. Remettez le filtre.

## 📚 Exercice 6 — `index_var` et `pause`

```yaml
- name: Demo index_var et pause
  hosts: db1.lab
  become: true
  vars:
    items_list: [un, deux, trois, quatre, cinq]
  tasks:
    - name: Iteration avec index
      ansible.builtin.copy:
        content: "Item {{ idx }} : {{ item }}\n"
        dest: "/tmp/loop-indexed-{{ idx }}.txt"
        mode: "0644"
      loop: "{{ items_list }}"
      loop_control:
        label: "{{ idx }}/{{ items_list | length }}"
        index_var: idx
        pause: 1
```

🔍 **Observation** :

- **`index_var: idx`** = nom de la variable d'index (par défaut, pas exposé). Permet
  de générer des noms uniques `loop-indexed-0.txt`, `loop-indexed-1.txt`, etc.
- **`pause: 1`** = attente de 1 seconde **entre chaque itération**. Utile pour des
  appels API rate-limités, ou des opérations longues à étaler.

**À vous.** L'index commence à 0. Modifiez le `label:` pour afficher `1/5`,
`2/5`, jusqu'à `5/5`.

## 📚 Exercice 7 — Boucle imbriquée et `loop_var`

Une tâche ne porte qu'**un seul** `loop:`. Pour parcourir « chaque utilisateur,
et pour chacun chaque fichier », il faut donc transformer la double boucle en
une seule, ou déléguer la boucle interne à un fichier de tâches. Attention :
`loop` n'est **pas** un mot-clé de `block:`. Poser `loop:` sur un `block`
échoue avec `'loop' is not a valid attribute for a Block`.

**Forme idiomatique : le filtre `subelements`.** Il produit une seule liste de
paires `[utilisateur, fichier]`. Dans la boucle, `item.0` est l'utilisateur et
`item.1` le fichier. Avant de lancer, comptez combien de tours fera la boucle :

```yaml
- name: Demo boucle imbriquee avec subelements
  hosts: db1.lab
  become: true
  vars:
    users:
      - { name: alice, files: [.bashrc, .vimrc] }
      - { name: bob, files: [.bashrc] }
  tasks:
    - name: Afficher chaque couple utilisateur/fichier
      ansible.builtin.debug:
        msg: "User {{ item.0.name }}, file {{ item.1 }}"
      loop: "{{ users | subelements('files') }}"
      loop_control:
        label: "{{ item.0.name }}/{{ item.1 }}"
```

**Seconde forme : `include_tasks` et `loop_var`.** Quand la boucle interne
doit porter plusieurs tâches, la tâche externe inclut un fichier de tâches en
boucle, et ce fichier contient sa propre boucle. Les deux boucles utiliseraient
`item` : `loop_var` renomme celui de chaque niveau. Créez `fichiers-user.yml`
à côté de `lab.yml` :

```yaml
- name: Inner loop sur les fichiers du user courant
  ansible.builtin.debug:
    msg: "User {{ user_item.name }}, file {{ file_item }}"
  loop: "{{ user_item.files }}"
  loop_control:
    loop_var: file_item
```

Puis, dans `lab.yml`, la tâche externe :

```yaml
  tasks:
    - name: Boucle externe sur les utilisateurs
      ansible.builtin.include_tasks: fichiers-user.yml
      loop: "{{ users }}"
      loop_control:
        loop_var: user_item
        label: "{{ user_item.name }}"
```

🔍 **Observation** : avec `subelements`, il y a trois tours. Une seule boucle suffit et `item`
n'est jamais ambigu. Avec `include_tasks`, `loop_var: user_item` renomme `item`
de la boucle externe et `loop_var: file_item` celui de la boucle interne. Sans
ces renommages, Ansible signale que la variable de boucle `item` est déjà
utilisée, et la boucle interne masque celle de l'externe.

## 📚 Exercice 8 — Le piège : `loop` refuse une chaîne

`loop:` n'accepte qu'une **liste**. Une variable qui contient un seul nom est
souvent écrite comme une simple chaîne :

```yaml
---
- name: Boucler sur une chaîne
  hosts: db1.lab
  gather_facts: false
  vars:
    paquets: "abc"
  tasks:
    - name: Afficher chaque paquet
      ansible.builtin.debug:
        msg: "Paquet : {{ item }}"
      loop: "{{ paquets }}"
```

Lancez : la tâche échoue, et le message dit ce que `loop` a reçu.

```text
fatal: [db1.lab]: FAILED! => {"msg": "Invalid data passed to 'loop', it requires a list, got this instead: abc. Hint: If you passed a list/dict of just one element, try adding wantlist=True to your lookup invocation or use q/query instead of lookup."}
```

Avec une version plus récente d'Ansible, le texte change
(``The `loop` value must resolve to a 'list', not 'str'``), mais la cause est la même.

**À vous.** Corrigez d'abord la donnée : écrivez `paquets: ["abc"]`. La boucle
fait un tour.

Si vous ne maîtrisez pas la variable, acceptez les deux formes dans la boucle :

```yaml
loop: "{{ [paquets] | flatten }}"
```

🔍 **Observation** : `[paquets]` met la valeur dans une liste. Si c'était déjà
une liste, `flatten` retire le niveau en trop. Essayez avec `"abc"`, puis avec
`["abc", "def"]` : un tour, puis deux.

## 🧹 Nettoyer les exercices

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/loop-*.txt"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_compta state=absent"
ansible db1.lab -b -m ansible.builtin.group -a "name=atelier_stages state=absent"
```

## 🔍 Observations à noter

- **`loop:`** est la forme recommandée depuis Ansible 2.5, à la place des anciens `with_*`.
- **`loop_control: label:`** est **obligatoire en pratique** sur les boucles de dicts.
- **`when:`** saute un élément, il ne supprime rien : pour supprimer, il faut une tâche `state: absent`.
- **`selectattr`**, **`map`**, **`sort`** et **`join`** tirent un résumé de la liste.
- **`dict2items`** convertit un dict en liste `[{key, value}]` pour boucler dessus.
- **`index_var:`** + **`pause:`** = options utiles pour le rythme et l'identification.
- **`subelements`** aplatit une double boucle en une seule ; **`loop_var:`** distingue les deux niveaux d'un `include_tasks` en boucle.
- **`loop:`** refuse une chaîne ou un dict : il lui faut une liste.

## 🤔 Questions de réflexion

1. Vous voulez créer des fichiers `/etc/myapp/conf.d/<name>.conf` à partir d'une
   liste de dicts `{name, content}`. Comment articulez-vous `loop:`, `template:`,
   et `loop_control:` ?

2. Un collègue écrit `paquets: nginx` au lieu de `paquets: [nginx]`. Préférez-vous
   corriger la donnée, ou accepter les deux formes dans la boucle ? Pourquoi ?

3. Vous bouclez sur 100 packages avec `package:` + `loop:`. C'est lent. Pourquoi
   `package: name: [...]` (sans loop) est-il bien plus rapide ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`loop_control: extended: true`** : expose `ansible_loop` avec
  `index`, `index0`, `first`, `last`, `length`, `revindex`, `previtem`, `nextitem`.
  Très utile pour des templates Jinja2 conditionnels (last item sans virgule, etc.).
- **`until:` + `retries:` + `delay:`** : retry d'une tâche jusqu'à condition
  satisfaite. Différent de `loop:` (qui itère sur des données).
- **Pattern flatten** : `loop: "{{ [list1, list2] | flatten }}"` pour fusionner
  plusieurs listes en une seule boucle.
- **`subelements`** : boucler sur des **sous-éléments** d'une liste de dicts —
  équivalent du SQL `JOIN`. Voir lab 22 (with-deprecated) pour la migration depuis
  `with_subelements`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/boucles-loop/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/boucles-loop/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
