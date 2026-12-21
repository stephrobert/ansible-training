# Lab 22 — Boucles legacy `with_*` (à migrer vers `loop:`)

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

🔗 [**Boucles legacy Ansible : with_items, with_dict, migration vers loop:**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-with-deprecated/)

Avant Ansible 2.5, on utilisait `with_items:`, `with_dict:`, `with_subelements:`,
`with_fileglob:`, `with_nested:`, etc. Depuis 2.5, **`loop:`** associé à des **filtres
Jinja2** (`dict2items`, `subelements`, `product`) est la forme recommandée pour la
plupart des cas. Les `with_*` ne sont **pas dépréciés** : la documentation d'Ansible
annonce qu'ils restent valides. Vous les croiserez dans beaucoup de playbooks
existants. Ce lab montre comment les lire et les convertir.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Reconnaître** les principales formes `with_items`, `with_dict`, `with_subelements`,
   `with_fileglob`, `with_nested`.
2. **Migrer** chaque forme vers son équivalent `loop:` + filtre Jinja2.
3. **Dire** ce qu'`ansible-lint --fix` corrige, et pourquoi il ne fait pas la migration.
4. **Diagnostiquer** les rares cas où la migration change la sémantique.
5. **Appliquer** la table de correspondance sur un code legacy fourni.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/legacy-* /tmp/loop-*"
```

## 📚 Exercice 1 — `with_items` → `loop:` (le plus simple)

```yaml
---
- name: Demo migration with_items
  hosts: db1.lab
  become: true
  tasks:
    - name: Forme legacy with_items
      ansible.builtin.copy:
        dest: "/tmp/legacy-{{ item }}.txt"
        content: "{{ item }}\n"
        mode: "0644"
      with_items: [pomme, banane, cerise]

    - name: Forme moderne loop
      ansible.builtin.copy:
        dest: "/tmp/loop-{{ item }}.txt"
        content: "{{ item }}\n"
        mode: "0644"
      loop: [pomme, banane, cerise]
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/lab.yml
```

🔍 **Observation** : sur une liste simple, les **deux formes** produisent les
mêmes fichiers.

**Une différence à connaître** : `with_items` ouvre les listes placées dans la
liste, `loop` non. Remplacez les deux listes par `[[pomme, banane], [cerise]]`
et mettez `ansible.builtin.debug` avec `msg: "{{ item }}"` à la place de `copy`.
Avant de lancer, prévoyez le nombre de tours de chaque tâche.

- `with_items` : trois tours, `pomme`, `banane`, `cerise`.
- `loop` : deux tours, `['pomme', 'banane']` puis `['cerise']`.

Pour retrouver le résultat de `with_items`, ajoutez `flatten(levels=1)` :

```yaml
loop: "{{ [['pomme', 'banane'], ['cerise']] | flatten(levels=1) }}"
```

## 📚 Exercice 2 — `with_dict` → `loop: + dict2items`

```yaml
- name: with_dict legacy
  ansible.builtin.copy:
    dest: "/tmp/legacy-port-{{ item.key }}.txt"
    content: "{{ item.key }} -> {{ item.value }}\n"
  with_dict:
    nginx: 80
    redis: 6379

- name: loop + dict2items moderne
  ansible.builtin.copy:
    dest: "/tmp/loop-port-{{ item.key }}.txt"
    content: "{{ item.key }} -> {{ item.value }}\n"
  loop: "{{ {'nginx': 80, 'redis': 6379} | dict2items }}"
```

🔍 **Observation** : `with_dict:` consomme un **dict directement** ; `loop:` veut
une **liste** donc on passe par `dict2items` qui produit
`[{key: nginx, value: 80}, ...]`. Output identique.

## 📚 Exercice 3 — `with_fileglob` → `loop: + query('fileglob')`

Créez d'abord un fichier à copier. Ansible cherche `files/` à côté du playbook :

```bash
mkdir labs/ecrire-code/boucles-with-deprecated/files
touch labs/ecrire-code/boucles-with-deprecated/files/app.conf
```

```yaml
- name: with_fileglob legacy
  ansible.builtin.copy:
    src: "{{ item }}"
    dest: "/tmp/legacy-glob-{{ item | basename }}"
  with_fileglob:
    - "files/*.conf"

- name: loop + query fileglob moderne
  ansible.builtin.copy:
    src: "{{ item }}"
    dest: "/tmp/loop-glob-{{ item | basename }}"
  loop: "{{ query('fileglob', 'files/*.conf') }}"
```

🔍 **Observation** : `with_fileglob:` est remplacé par **`query('fileglob', ...)`**
qui retourne une liste de chemins. **`query`** est préféré à **`lookup`** ici parce
qu'il retourne **toujours une liste** (même vide), ce que `loop:` exige.

C'est un cas où la conversion n'apporte rien : la documentation d'Ansible conseille de
garder `with_fileglob:`, plus lisible.

## 📚 Exercice 4 — `with_subelements` → `loop: + subelements`

```yaml
- name: Demo subelements
  vars:
    users:
      - name: alice
        ssh_keys:
          - "ssh-ed25519 AAAA1 alice-laptop"
          - "ssh-ed25519 AAAA2 alice-server"
      - name: bob
        ssh_keys:
          - "ssh-ed25519 BBBB1 bob-laptop"
  tasks:
    - name: with_subelements legacy
      ansible.builtin.debug:
        msg: "{{ item.0.name }} a la cle {{ item.1 }}"
      with_subelements:
        - "{{ users }}"
        - ssh_keys

    - name: loop + subelements moderne
      ansible.builtin.debug:
        msg: "{{ item.0.name }} a la cle {{ item.1 }}"
      loop: "{{ users | subelements('ssh_keys') }}"
```

🔍 **Observation** : `subelements` produit une **liste de paires `(parent, child)`** :

```
[
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA1 alice-laptop"),
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA2 alice-server"),
  ({name: bob, ssh_keys: [...]}, "ssh-ed25519 BBBB1 bob-laptop"),
]
```

Les tours et `item.1` sont les mêmes dans les deux formes. **`item.0` diffère** :
`with_subelements` en retire la clé parcourue (ici `ssh_keys`), le filtre
`subelements` la garde. Affichez `item.0` dans les deux tâches pour le voir.

## 📚 Exercice 5 — `with_nested` → `loop: + product | list`

```yaml
- name: with_nested legacy
  ansible.builtin.debug:
    msg: "{{ item.0 }} et {{ item.1 }}"
  with_nested:
    - [a, b]
    - [1, 2]
  # Iterations : (a,1), (a,2), (b,1), (b,2)

- name: loop + product moderne
  ansible.builtin.debug:
    msg: "{{ item.0 }} et {{ item.1 }}"
  loop: "{{ ['a', 'b'] | product([1, 2]) | list }}"
```

🔍 **Observation** : `product` (filtre Jinja2) produit le **produit cartésien** —
toutes les combinaisons. Pratique pour : **users × hosts**, **services × environments**.

## 📚 Exercice 6 — Ce que fait `ansible-lint`, et ce qu'il ne fait pas

`ansible-lint` va-t-il signaler vos `with_*` et les convertir ? Vérifiez-le sur
une copie :

```bash
cd labs/ecrire-code/boucles-with-deprecated
cp lab.yml copie.yml
ansible-lint copie.yml
ansible-lint --fix copie.yml
diff lab.yml copie.yml
rm copie.yml
cd $ANSIBLE_TRAINING
```

🔍 **Observation** : aucun message ne parle de `with_items` ni de `with_dict`, et
`--fix` les laisse tels quels. `ansible-lint` n'a pas de règle sur ce sujet.
Il peut signaler ou corriger autre chose dans votre fichier, par exemple un
module écrit sans son nom complet ou des espaces.

La migration se fait donc à la main :

1. trouvez les `with_*` : `grep -rn "with_" labs/ecrire-code/` ;
2. convertissez une tâche à la fois ;
3. relancez le playbook et comparez les éléments parcourus avant et après.

## 📚 Exercice 7 — Le piège : `with_random_choice`

`with_random_choice:` tire **un** élément au hasard dans une liste. Il ne
parcourt pas la liste :

```yaml
- name: with_random_choice legacy
  ansible.builtin.debug:
    msg: "Item : {{ item }}"
  with_random_choice: [nginx, redis, mariadb]
```

Le filtre `random` fait le même tirage. Aucune boucle n'est nécessaire :

```yaml
- name: Filtre random
  ansible.builtin.debug:
    msg: "Item : {{ ['nginx', 'redis', 'mariadb'] | random }}"
```

**À vous.** Un collègue propose
`loop: "{{ ['nginx', 'redis', 'mariadb'] | random | list }}"`. Essayez sa version.

🔍 **Observation** : la boucle affiche les **lettres** du mot tiré, `n`, `g`,
`i`, `n`, `x`. `random` rend une chaîne, et `list` la découpe. Pour garder une
boucle, mettez le tirage entre crochets :

```yaml
loop: "{{ [['nginx', 'redis', 'mariadb'] | random] }}"
```

## 🧹 Nettoyer les exercices

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/legacy-* /tmp/loop-*"
rm labs/ecrire-code/boucles-with-deprecated/files/app.conf
rmdir labs/ecrire-code/boucles-with-deprecated/files
```

## 🔍 Observations à noter

- **`loop:`** est recommandé dans la plupart des cas depuis Ansible 2.5. Les `with_*` restent valides.
- **`with_items:`** ouvre un niveau de liste → **`loop: + flatten(levels=1)`** si la liste en contient d'autres.
- **`with_dict:`** → **`loop: + dict2items`**.
- **`with_fileglob:`** : à garder, ou **`loop: + query('fileglob', ...)`**.
- **`with_subelements:`** → **`loop: + subelements`** (filtre Jinja2).
- **`with_nested:`** → **`loop: + product | list`**.
- **`with_random_choice:`** → filtre **`random`**, sans boucle.
- **`ansible-lint`** ne signale pas les `with_*` et ne les convertit pas.

## 🤔 Questions de réflexion

1. Pourquoi Ansible garde-t-il les `with_*` ? Quel serait le coût d'un retrait
   pour les playbooks existants ?

2. La forme `with_items: "{{ packages }}"` (avec interpolation) marche depuis
   longtemps. La forme `loop: "{{ packages }}"` aussi. Quelle est la **différence
   technique** entre les deux ? (indice : voir le concept de `lookup` plugin).

3. Vous reprenez un playbook avec 50 `with_*`. Lesquels convertissez-vous en
   premier ? Comment vérifiez-vous que rien n'a changé ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`with_first_found`** : ce n'est pas une boucle sur tous les éléments, il s'arrête
  au premier fichier trouvé. Cherchez `first_found` dans la documentation avant
  de le convertir.
- **Code existant** : convertissez quand vous modifiez déjà la tâche. Un
  playbook qui fonctionne avec des `with_*` n'a pas besoin d'être réécrit en
  urgence.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/boucles-with-deprecated/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/boucles-with-deprecated/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
