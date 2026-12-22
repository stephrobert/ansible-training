# Boucles `loop:` (`loop_control`, `dict2items`)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est autonome. Les VM du lab doivent répondre au ping
> Ansible. Depuis la racine du dépôt :
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Cinq `pong` sont attendus : `localhost` et les quatre VM. Sinon, lancez à la
> racine du dépôt :
>
> ```bash
> mise install
> dsoxlab provision
> ```
>
> Le détail est dans le [README racine](../../../README.md#-démarrage-rapide).

## 🧠 Rappel

🔗 [**Boucles Ansible : loop, loop_control, dict2items**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/)

`loop:` répète une tâche sur une **liste**, ou sur un **dict** converti par
`dict2items`. C'est la forme recommandée depuis Ansible 2.5. Les formes
`with_items:`, `with_dict:` et les autres `with_*` restent valides.
`loop_control:` règle l'affichage (`label`), la pause (`pause`), l'index
(`index_var`) et le nom de la variable de boucle (`loop_var`). C'est la base de
tout playbook qui crée plusieurs ressources : utilisateurs, paquets, services,
fichiers.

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

## 📚 Exercice 1 : boucle simple sur une liste de chaînes

Créez `labs/ecrire-code/boucles-loop/lab.yml` :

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

```text
TASK [Creer un fichier par fruit] **********************************************
changed: [db1.lab] => (item=pomme)
changed: [db1.lab] => (item=banane)
changed: [db1.lab] => (item=cerise)
```

🔍 **Observation** : trois itérations, trois fichiers créés. Chaque ligne
affiche la valeur de `item`. Pour une liste de chaînes, c'est lisible. Sur des
dicts, il faudra `loop_control: label:`.

## 📚 Exercice 2 : liste de dicts, `label` et `when`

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

**Lancez** le playbook, comme à l'exercice 1. Les trois groupes sont créés, et
chaque ligne affiche le dict entier :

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

```text
db1.lab | CHANGED | rc=0 >>
atelier_ventes:x:4103:
```

🔍 **Observation** : le groupe `atelier_ventes` est **toujours là**. Avec
`when:`, Ansible saute l'élément : il ne crée rien, mais ne supprime rien non
plus.

## 📚 Exercice 3 : supprimer ce qui n'est plus actif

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

La commande `getent` de l'exercice 2 échoue maintenant, parce que le groupe
n'existe plus :

```text
[ERROR]: Task failed: Module failed: The command exited with a non-zero return code.
Origin: <adhoc 'ansible.builtin.command' task>

{'action': 'ansible.builtin.command', 'args': {'_raw_params': 'getent group atelier_ventes'}, 'timeout': 0, [...]

db1.lab | FAILED | rc=2 >>
The command exited with a non-zero return code.
```

`rc=2` est le code de retour de `getent` quand il ne trouve pas le groupe.

Relancez encore une fois le playbook : le `PLAY RECAP` affiche `changed=0`.

🔍 **Observation** : la liste décide de tout. Pour retirer un autre groupe, vous
passez son `actif` à `false`, sans toucher aux tâches. N'écrivez jamais le nom
du groupe à supprimer dans la tâche : il faudrait alors la modifier à chaque
départ.

**À vous.** Pour un compte, le module est `ansible.builtin.user`, et retirer le
compte ne retire pas forcément son répertoire personnel. Cherchez l'option qui
le fait :

```bash
ansible-doc ansible.builtin.user
```

Dans le pager, tapez `/` suivi d'un mot à chercher, puis Entrée. `n` passe à
l'occurrence suivante, `q` quitte.

<details>
<summary>Réponse</summary>

L'option `remove` :

```text
   remove  This only affects `state=absent', it attempts to remove
           directories associated with the user.
```

Elle n'agit qu'avec `state: absent`.

</details>

## 📚 Exercice 4 : résumer une liste avec des filtres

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

`selectattr('present')` garde les éléments où `present` est vrai.

**À vous.** Ajoutez les filtres suivants un par un, chacun au bout de
l'expression, juste avant `}}`. Laissez le `| list` en place. Relancez à chaque
fois :

| Filtre à ajouter au bout | Ce qu'il fait | Résultat |
| --- | --- | --- |
| `map(attribute='prenom')` | ne garde que le champ `prenom` | `zoe`, `lea` |
| `sort` | trie | `lea`, `zoe` |
| `join(' + ')` | assemble en une seule chaîne | `lea + zoe` |

Le dernier pas affiche :

```text
ok: [db1.lab] => {
    "msg": "lea + zoe"
}
```

🔍 **Observation** : `rejectattr('present')` fait l'inverse de `selectattr`.
Essayez-le : il ne reste que `marc`.

## 📚 Exercice 5 : boucler sur un dict avec `dict2items`

`loop:` veut une **liste**. Pour boucler sur un **dict**, on utilise le filtre
`dict2items` qui convertit `{a: 1, b: 2}` en `[{key: a, value: 1}, {key: b, value: 2}]`.
Remplacez le contenu de `lab.yml` :

```yaml
---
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

```text
changed: [db1.lab] => (item=nginx=80)
changed: [db1.lab] => (item=redis=6379)
changed: [db1.lab] => (item=postgresql=5432)
```

🔍 **Observation** : `item.key` vaut `nginx`, `redis` puis `postgresql`, et
`item.value` vaut `80`, `6379` puis `5432`. Le `label:` affiche `(item=nginx=80)`.

**À vous.** Retirez `| dict2items` et relancez. Avant de lire la suite, prédisez
ce que le message reprochera.

<details>
<summary>Réponse</summary>

```text
[ERROR]: The `loop` value must resolve to a 'list', not 'dict'.
Origin: $ANSIBLE_TRAINING/labs/ecrire-code/boucles-loop/lab.yml:16:13

14         dest: "/tmp/loop-port-{{ item.key }}.txt"
15         mode: "0644"
16       loop: "{{ ports }}"
               ^ column 13

Provide a list of items/templates, or a template resolving to a list.

fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "The `loop` value must resolve to a 'list', not 'dict'."}
```

Le chemin complet de votre dépôt apparaît à la place de `$ANSIBLE_TRAINING`. Le
message nomme le type reçu (`dict`), le fichier, la ligne et la colonne.
Remettez le filtre.

</details>

## 📚 Exercice 6 : `index_var` et `pause`

Remplacez le contenu de `lab.yml` :

```yaml
---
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

- **`index_var: idx`** donne un nom à l'index de l'itération, qui n'est pas
  exposé sans lui. Il sert ici à des noms uniques : `loop-indexed-0.txt`,
  `loop-indexed-1.txt`, etc.
- **`pause: 1`** attend une seconde **entre deux itérations**. Utile pour une
  API qui limite le nombre d'appels, ou pour étaler des opérations longues.

**À vous.** L'index commence à 0, donc le label affiche `0/5` au premier tour.
Modifiez le `label:` pour afficher `1/5`, `2/5`, jusqu'à `5/5` :

```text
changed: [db1.lab] => (item=1/5)
changed: [db1.lab] => (item=2/5)
changed: [db1.lab] => (item=3/5)
changed: [db1.lab] => (item=4/5)
changed: [db1.lab] => (item=5/5)
```

## 📚 Exercice 7 : boucle imbriquée et `loop_var`

Une tâche ne porte qu'**un seul** `loop:`. Pour parcourir « chaque compte, et
pour chacun chaque fichier », il faut donc confier la boucle interne à un
fichier de tâches, ou transformer la double boucle en une seule. Attention :
`loop` n'est **pas** un mot-clé de `block:`. Poser `loop:` sur un `block`
échoue avec `'loop' is not a valid attribute for a Block`.

**Première forme : `include_tasks` et `loop_var`.** La tâche externe inclut un
fichier de tâches à chaque tour, et ce fichier porte sa propre boucle. Les deux
boucles utiliseraient `item` : `loop_var` donne un autre nom à celle de chaque
niveau. Créez `fichiers-compte.yml` à côté de `lab.yml` :

```yaml
---
- name: Boucle interne sur les fichiers du compte courant
  ansible.builtin.debug:
    msg: "Compte {{ compte.nom }}, fichier {{ fichier }}"
  loop: "{{ compte.fichiers }}"
  loop_control:
    loop_var: fichier
```

Puis remplacez le contenu de `lab.yml` :

```yaml
---
- name: Boucle imbriquee avec include_tasks
  hosts: db1.lab
  gather_facts: false
  vars:
    comptes:
      - { nom: nadia, fichiers: [.profile, .gitconfig, .vimrc] }
      - { nom: yann, fichiers: [.profile] }
  tasks:
    - name: Boucle externe sur les comptes
      ansible.builtin.include_tasks: fichiers-compte.yml
      loop: "{{ comptes }}"
      loop_control:
        loop_var: compte
        label: "{{ compte.nom }}"
```

Lancez. Le fichier est inclus deux fois, une par compte, et chaque inclusion
affiche ses propres lignes :

```text
ok: [db1.lab] => (item=.profile) => {
    "msg": "Compte nadia, fichier .profile"
}
ok: [db1.lab] => (item=.gitconfig) => {
    "msg": "Compte nadia, fichier .gitconfig"
}
ok: [db1.lab] => (item=.vimrc) => {
    "msg": "Compte nadia, fichier .vimrc"
}
...
ok: [db1.lab] => (item=.profile) => {
    "msg": "Compte yann, fichier .profile"
}
```

Sans ces `loop_var`, Ansible avertit que les deux boucles se disputent le même
nom :

```text
[WARNING]: The variable 'item' is already in use.
...
You should set the `loop_var` value in the `loop_control` option for the task to something else to avoid variable collisions and unexpected behavior.
```

**Seconde forme : le filtre `subelements`.** Il produit une seule liste de
paires `[compte, fichier]`. Dans la boucle, `item.0` est le compte et `item.1`
le fichier.

**À vous.** Remplacez la tâche externe par **une seule** tâche
`ansible.builtin.debug` qui affiche les mêmes messages avec
`loop: "{{ comptes | subelements('fichiers') }}"`, et un label
`nadia/.profile`. Avant de lancer, comptez combien de tours fera la boucle.

<details>
<summary>Réponse</summary>

Quatre tours : trois fichiers pour `nadia`, un pour `yann`.

```text
ok: [db1.lab] => (item=nadia/.profile) => {
    "msg": "Compte nadia, fichier .profile"
}
ok: [db1.lab] => (item=nadia/.gitconfig) => {
    "msg": "Compte nadia, fichier .gitconfig"
}
ok: [db1.lab] => (item=nadia/.vimrc) => {
    "msg": "Compte nadia, fichier .vimrc"
}
ok: [db1.lab] => (item=yann/.profile) => {
    "msg": "Compte yann, fichier .profile"
}
```

Le message s'écrit `"Compte {{ item.0.nom }}, fichier {{ item.1 }}"` et le
label `"{{ item.0.nom }}/{{ item.1 }}"`.

</details>

🔍 **Observation** : avec `subelements`, une seule boucle suffit et `item` n'est
jamais ambigu. `include_tasks` reste utile quand la boucle interne porte
plusieurs tâches.

## 📚 Exercice 8 : le piège, `loop` refuse une chaîne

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
[ERROR]: The `loop` value must resolve to a 'list', not 'str'.
Origin: $ANSIBLE_TRAINING/labs/ecrire-code/boucles-loop/lab.yml:11:13

 9       ansible.builtin.debug:
10         msg: "Paquet : {{ item }}"
11       loop: "{{ paquets }}"
               ^ column 13

Provide a list of items/templates, or a template resolving to a list.

fatal: [db1.lab]: FAILED! => {"msg": "The `loop` value must resolve to a 'list', not 'str'."}
```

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

Le groupe `atelier_ventes` a déjà été retiré à l'exercice 3.

## 🔍 Observations à noter

- **`loop:`** est la forme recommandée depuis Ansible 2.5. Les formes `with_*` restent valides.
- **`loop_control: label:`** est **obligatoire en pratique** sur les boucles de dicts.
- **`when:`** saute un élément, il ne supprime rien : pour supprimer, il faut une tâche `state: absent`.
- **`selectattr`**, **`map`**, **`sort`** et **`join`** tirent un résumé de la liste.
- **`dict2items`** convertit un dict en liste `[{key, value}]` pour boucler dessus.
- **`index_var:`** et **`pause:`** règlent l'identification et le rythme des itérations.
- **`subelements`** aplatit une double boucle en une seule ; **`loop_var:`** distingue les deux niveaux d'un `include_tasks` en boucle.
- **`loop:`** refuse une chaîne ou un dict : il lui faut une liste.

## 🤔 Questions de réflexion

1. Vous voulez créer des fichiers `/etc/myapp/conf.d/<name>.conf` à partir d'une
   liste de dicts `{name, content}`. Comment articulez-vous `loop:`, `template:`
   et `loop_control:` ?

   <details>
   <summary>Réponse</summary>

   Une seule tâche `ansible.builtin.template` avec `loop:` sur la liste. Le
   `dest:` utilise le champ du tour : `/etc/myapp/conf.d/{{ item.name }}.conf`.
   Le modèle Jinja2 lit `item.content`. `loop_control: label: "{{ item.name }}"`
   évite d'afficher tout le contenu à chaque tour.

   </details>

2. Un collègue écrit `paquets: nginx` au lieu de `paquets: [nginx]`. Préférez-vous
   corriger la donnée, ou accepter les deux formes dans la boucle ? Pourquoi ?

   <details>
   <summary>Réponse</summary>

   Si vous tenez la donnée, corrigez-la : une liste reste une liste, et l'erreur
   de l'exercice 8 la signale tout de suite. Si la variable vient d'ailleurs (un
   inventaire tenu par une autre équipe, un `-e` en ligne de commande),
   acceptez les deux formes avec `[paquets] | flatten`.

   </details>

3. Vous bouclez sur 100 paquets avec `package:` et `loop:`. C'est lent. Pourquoi
   `package: name: [...]` (sans boucle) est-il bien plus rapide ?

   <details>
   <summary>Réponse</summary>

   Avec `loop:`, le module s'exécute une fois par paquet : 100 allers-retours
   vers la machine et 100 passages du gestionnaire de paquets. Avec une liste
   dans `name:`, le module s'exécute une fois et le gestionnaire installe tout
   en une seule transaction.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`loop_control: extended: true`** : expose `ansible_loop` avec
  `index`, `index0`, `first`, `last`, `length`, `revindex`, `previtem`, `nextitem`.
  Très utile dans un modèle Jinja2, par exemple pour ne pas mettre de virgule
  après le dernier élément.
- **`until:` + `retries:` + `delay:`** : rejoue une tâche jusqu'à ce qu'une
  condition soit vraie. Différent de `loop:`, qui itère sur des données.
- **Fusionner des listes** : `loop: "{{ [list1, list2] | flatten }}"` parcourt
  plusieurs listes en une seule boucle.
- **`subelements`** : boucler sur les **sous-éléments** d'une liste de dicts,
  comme une jointure SQL. Le lab « Boucles legacy with_* : migrer vers loop »
  montre la migration depuis `with_subelements`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/boucles-loop/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml

# Profil production, le plus strict
ansible-lint --profile production labs/ecrire-code/boucles-loop/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
