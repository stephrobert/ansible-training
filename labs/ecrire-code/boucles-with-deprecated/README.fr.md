# Boucles legacy `with_*` (à migrer vers `loop:`)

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
5. **Vérifier** que les éléments parcourus restent les mêmes après la conversion.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.shell -a "rm -rf /tmp/legacy-* /tmp/loop-*"
```

## 📚 Exercice 1 — `with_items` → `loop:` (le plus simple)

Créez le fichier `labs/ecrire-code/boucles-with-deprecated/lab.yml` avec ce
contenu. Il servira à tous les exercices :

```yaml
---
- name: Comparer with et loop
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Ancienne forme with_items
      ansible.builtin.file:
        path: "/tmp/legacy-{{ item }}"
        state: directory
        mode: "0755"
      with_items: [journaux, sauvegardes, rapports]

    - name: Forme moderne loop
      ansible.builtin.file:
        path: "/tmp/loop-{{ item }}"
        state: directory
        mode: "0755"
      loop: [journaux, sauvegardes, rapports]
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/boucles-with-deprecated/lab.yml
```

🔍 **Observation** : sur une liste simple, les **deux formes** font les mêmes
tours, et chacune crée trois dossiers.

**Relancez** la même commande. Les dossiers existent déjà : chaque tâche
affiche `ok` au lieu de `changed`, et le `PLAY RECAP` montre `changed=0`.
Un playbook qui ne change plus rien au second passage est **idempotent**.
`dsoxlab check` rejoue la solution du challenge pour le vérifier.

**Une différence à connaître** : `with_items` ouvre les listes placées dans la
liste, `loop` non. Ajoutez ces deux tâches à la fin du fichier :

```yaml
    - name: Listes dans une liste avec with_items
      ansible.builtin.debug:
        msg: "{{ item }}"
      with_items: [[lundi, mardi], [samedi]]

    - name: Listes dans une liste avec loop
      ansible.builtin.debug:
        msg: "{{ item }}"
      loop: [[lundi, mardi], [samedi]]
```

Avant de lancer, prévoyez le nombre de tours de chaque tâche.

- `with_items` : trois tours, `lundi`, `mardi`, `samedi`.
- `loop` : deux tours, `['lundi', 'mardi']` puis `['samedi']`.

Pour retrouver le résultat de `with_items`, remplacez la ligne `loop:` de la
dernière tâche :

```yaml
      loop: "{{ [['lundi', 'mardi'], ['samedi']] | flatten(levels=1) }}"
```

## 📚 Exercice 2 — `with_dict` → `loop: + dict2items`

Ajoutez cette tâche à la fin de `lab.yml` :

```yaml
    - name: Dossiers avec with_dict
      ansible.builtin.file:
        path: "/tmp/legacy-{{ item.key }}"
        state: directory
        mode: "{{ item.value }}"
      with_dict:
        prive: "0700"
        partage: "0755"
```

`with_dict` parcourt un dictionnaire. À chaque tour, `item.key` contient la clé
et `item.value` la valeur.

**À vous.** Écrivez à la suite la même tâche avec `loop:`, pour créer
`/tmp/loop-prive` et `/tmp/loop-partage` avec les mêmes droits. `loop:` veut une
**liste** : le filtre `dict2items` transforme le dictionnaire en liste de paires
`[{key: prive, value: "0700"}, ...]`. Lancez, puis comparez les droits :

```bash
ansible db1.lab -m ansible.builtin.shell -a "ls -ld /tmp/legacy-p* /tmp/loop-p*"
```

**Réponse**, à lire après votre essai :

```yaml
    - name: Dossiers avec loop et dict2items
      ansible.builtin.file:
        path: "/tmp/loop-{{ item.key }}"
        state: directory
        mode: "{{ item.value }}"
      loop: "{{ {'prive': '0700', 'partage': '0755'} | dict2items }}"
```

**Rendre la sortie lisible.** Regardez la ligne affichée à chaque tour : Ansible
y écrit la paire entière, `(item={'key': 'prive', 'value': '0700'})`. Ajoutez
ces lignes à votre tâche, au même niveau que `loop:`, puis relancez :

```yaml
      loop_control:
        label: "{{ item.key }}"
```

🔍 **Observation** : la ligne devient `(item=prive)`. `label` change seulement
l'affichage, pas les données parcourues.

## 📚 Exercice 3 — `with_fileglob` → `loop: + query('fileglob')`

Créez d'abord un fichier à copier. Ansible cherche `files/` à côté du playbook :

```bash
mkdir labs/ecrire-code/boucles-with-deprecated/files
touch labs/ecrire-code/boucles-with-deprecated/files/app.conf
```

Ajoutez ces deux tâches au **premier** play, celui de l'exercice 1 :

```yaml
    - name: Copier avec with_fileglob
      ansible.builtin.copy:
        src: "{{ item }}"
        dest: "/tmp/legacy-glob-{{ item | basename }}"
        mode: "0644"
      with_fileglob:
        - "files/*.conf"

    - name: Copier avec loop et query
      ansible.builtin.copy:
        src: "{{ item }}"
        dest: "/tmp/loop-glob-{{ item | basename }}"
        mode: "0644"
      loop: "{{ query('fileglob', 'files/*.conf') }}"
```

🔍 **Observation** : `with_fileglob:` est remplacé par **`query('fileglob', ...)`**
qui retourne une liste de chemins. **`query`** est préféré à **`lookup`** ici parce
qu'il retourne **toujours une liste** (même vide), ce que `loop:` exige.

C'est un cas où la conversion n'apporte rien : la documentation d'Ansible conseille de
garder `with_fileglob:`, plus lisible.

## 📚 Exercice 4 — `with_subelements` → `loop: + subelements`

Chaque utilisateur possède plusieurs clés SSH. Il faut un tour **par clé**, en
gardant le nom de l'utilisateur. Ajoutez ce second play à la fin de `lab.yml`,
sans décalage à gauche :

```yaml
- name: Parcourir une liste dans une liste
  hosts: db1.lab
  gather_facts: false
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
    - name: Clés avec with_subelements
      ansible.builtin.debug:
        msg: "{{ item.0.name }} : {{ item.1 }}"
      with_subelements:
        - "{{ users }}"
        - ssh_keys
```

Lancez et comptez les tours : trois, un par clé. `item.0` est l'utilisateur,
`item.1` est sa clé.

**À vous.** Écrivez à la suite la même tâche avec `loop:`. Le filtre s'appelle
`subelements`. Il s'applique à `users` et reçoit entre parenthèses le nom de la
clé à parcourir.

**Réponse**, à lire après votre essai :

```yaml
    - name: Clés avec loop et subelements
      ansible.builtin.debug:
        msg: "{{ item.0.name }} : {{ item.1 }}"
      loop: "{{ users | subelements('ssh_keys') }}"
```

🔍 **Observation** : `subelements` produit une **liste de paires**, un
utilisateur et une de ses clés :

```text
[
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA1 alice-laptop"),
  ({name: alice, ssh_keys: [...]}, "ssh-ed25519 AAAA2 alice-server"),
  ({name: bob, ssh_keys: [...]}, "ssh-ed25519 BBBB1 bob-laptop"),
]
```

Les tours et `item.1` sont les mêmes dans les deux formes. **`item.0` diffère** :
`with_subelements` en retire la clé parcourue (ici `ssh_keys`), le filtre
`subelements` la garde. Affichez `item.0` dans les deux tâches pour le voir.

## 📚 Exercice 5 — Vérifier que les éléments sont les mêmes

Compter les tours ne suffit pas : il faut comparer les **éléments**. `register`
garde le résultat d'une tâche. Pour une boucle, `results` contient une entrée par
tour, et chaque entrée garde son élément sous la clé `item`.

Dans le second play, ajoutez `register: ancien` à la tâche `with_subelements` et
`register: nouveau` à la tâche `loop`, au même niveau que `ansible.builtin.debug:`.
Ajoutez ensuite cette tâche à la fin du fichier :

```yaml
    - name: Comparer les éléments parcourus
      ansible.builtin.debug:
        msg: "{{ avant == apres }}"
      vars:
        avant: "{{ ancien.results | map(attribute='item') | list }}"
```

**À vous.** Ajoutez sous `avant:` une ligne `apres:` qui lit `nouveau` de
la même façon. Tant qu'elle manque, la tâche échoue : `apres` n'est pas
défini.

Avant de lancer, prévoyez le résultat : `true` ou `false` ? Relisez la fin de
l'exercice 4 pour répondre.

**Réponse**, à lire après votre essai :

```yaml
        apres: "{{ nouveau.results | map(attribute='item') | list }}"
```

Le résultat est `false` : `item.0` n'a pas le même contenu dans les deux formes.

**À vous.** La tâche n'emploie que `item.0.name` et `item.1`. Comparez seulement
les clés SSH : remplacez `'item'` par `'item.1'` dans les deux lignes, puis
relancez. Le résultat devient `true`.

🔍 **Observation** : la migration est bonne si les valeurs **employées par la
tâche** sont les mêmes, dans le même ordre. Si la tâche avait lu
`item.0.ssh_keys`, elle aurait changé de comportement.

## 📚 Exercice 6 — `with_nested` → `loop: + product | list`

Ajoutez ces deux tâches à la fin de `lab.yml` :

```yaml
    - name: Combinaisons avec with_nested
      ansible.builtin.debug:
        msg: "{{ item.0 }} et {{ item.1 }}"
      with_nested:
        - [a, b]
        - [1, 2]
      # Iterations : (a,1), (a,2), (b,1), (b,2)

    - name: Combinaisons avec loop et product
      ansible.builtin.debug:
        msg: "{{ item.0 }} et {{ item.1 }}"
      loop: "{{ ['a', 'b'] | product([1, 2]) | list }}"
```

🔍 **Observation** : `product` (filtre Jinja2) produit le **produit cartésien** —
toutes les combinaisons. Pratique pour : **users × hosts**, **services × environments**.

## 📚 Exercice 7 — Ce que fait `ansible-lint`, et ce qu'il ne fait pas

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

## 📚 Exercice 8 — Le piège : `with_random_choice`

`with_random_choice:` tire **un** élément au hasard dans une liste. Il ne
parcourt pas la liste :

```yaml
    - name: Tirage avec with_random_choice
      ansible.builtin.debug:
        msg: "Item : {{ item }}"
      with_random_choice: [nginx, redis, mariadb]
```

Le filtre `random` fait le même tirage. Aucune boucle n'est nécessaire :

```yaml
    - name: Tirage avec le filtre random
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
ansible db1.lab -b -m ansible.builtin.shell -a "rm -rf /tmp/legacy-* /tmp/loop-*"
rm labs/ecrire-code/boucles-with-deprecated/files/app.conf
rmdir labs/ecrire-code/boucles-with-deprecated/files
```

## 🔍 Observations à noter

- **`loop:`** est recommandé dans la plupart des cas depuis Ansible 2.5. Les `with_*` restent valides.
- **`with_items:`** ouvre un niveau de liste → **`loop: + flatten(levels=1)`** si la liste en contient d'autres.
- **`with_dict:`** → **`loop: + dict2items`**.
- **`loop_control: label`** choisit ce qui s'affiche à chaque tour.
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

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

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
