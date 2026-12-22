# Types collections : listes, dicts et structures imbriquées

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
> mise run provision
> ```
>
> Le détail est dans le [README racine](../../../README.md#-démarrage-rapide).

## 🧠 Rappel

🔗 [**Types collections Ansible : list, dict, nested**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/types-collections/)

Au-delà des chaînes, des nombres et des booléens, Ansible manipule deux
structures : la **liste** (`[git, curl]`) et le **dict** (`{host: db1.lab,
port: 5432}`). Elles s'imbriquent : une liste de dicts décrit un parc de
comptes ou de services, un dict peut porter une liste. On y accède par la
notation pointée (`compte.nom`) ou par crochets (`compte['nom']`), on les
filtre avec `selectattr`, on en extrait un champ avec `map`, et on les écrit
dans un fichier avec une boucle `{% for %}`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Déclarer** une liste, un dict et une liste de dicts en YAML.
2. **Accéder** à un champ imbriqué (`comptes[0].groupes[1]`).
3. **Choisir** entre notation pointée et crochets.
4. **Filtrer** une liste de dicts avec `selectattr` et en extraire un champ
   avec `map`.
5. **Écrire** un fichier depuis une liste avec une boucle `{% for %}` dans
   `content:`.
6. **Diagnostiquer** un accès au mauvais niveau d'imbrication.

## 🔧 Préparation

Tous les exercices visent **db1.lab**. Placez-vous à la racine du dépôt et
vérifiez que la machine répond :

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
```

## 📚 Exercice 1 : une liste et un dict

Créez `labs/ecrire-code/types-collections/lab.yml` :

```yaml
---
- name: Découvrir les collections
  hosts: db1.lab
  gather_facts: false
  vars:
    paquets:
      - git
      - curl
      - tree
    base:
      host: db1.lab
      port: 5432
      nom: inventaire
  tasks:
    - name: Afficher chaque paquet
      ansible.builtin.debug:
        msg: "Paquet : {{ item }}"
      loop: "{{ paquets }}"

    - name: Afficher la connexion à la base
      ansible.builtin.debug:
        msg: "{{ base.host }}:{{ base.port }}/{{ base.nom }}"
```

**Avant de lancer**, prédisez : combien de lignes `Paquet :` la première tâche
affiche-t-elle, et quel texte la seconde ?

```bash
ansible-playbook labs/ecrire-code/types-collections/lab.yml
```

<details><summary>Réponse</summary>

```text
TASK [Afficher chaque paquet] **************************************************
ok: [db1.lab] => (item=git) => {
    "msg": "Paquet : git"
}
ok: [db1.lab] => (item=curl) => {
    "msg": "Paquet : curl"
}
ok: [db1.lab] => (item=tree) => {
    "msg": "Paquet : tree"
}

TASK [Afficher la connexion à la base] *****************************************
ok: [db1.lab] => {
    "msg": "db1.lab:5432/inventaire"
}
```

Trois itérations : `loop:` parcourt la liste, et `item` vaut une chaîne à
chaque tour. Le dict, lui, ne se parcourt pas ici : on lit ses clés une par
une, `base.host`, `base.port`, `base.nom`.

</details>

## 📚 Exercice 2 : une liste de dicts

Chaque élément d'une liste peut être un dict, avec ses propres champs, dont une
liste. Remplacez le contenu de `lab.yml` :

```yaml
---
- name: Découvrir les collections
  hosts: db1.lab
  gather_facts: false
  vars:
    comptes:
      - nom: lea
        shell: /bin/bash
        groupes: [dev, docker]
      - nom: omar
        shell: /bin/sh
        groupes: [ops]
      - nom: ines
        shell: /bin/bash
        groupes: [ops, backup]
  tasks:
    - name: Afficher le shell de chaque compte
      ansible.builtin.debug:
        msg: "{{ item.nom }} utilise {{ item.shell }}"
      loop: "{{ comptes }}"
```

**Lancez** le playbook. Chaque ligne affiche le dict entier en en-tête :

```text
ok: [db1.lab] => (item={'nom': 'lea', 'shell': '/bin/bash', 'groupes': ['dev', 'docker']}) => {
    "msg": "lea utilise /bin/bash"
}
```

Ajoutez à la tâche un `loop_control:` avec `label: "{{ item.nom }}"`, au même
niveau que `loop:`, et relancez. L'en-tête devient `(item=lea)`.

Ajoutez ensuite une tâche `debug` qui affiche **le deuxième groupe du premier
compte**. Les listes se comptent à partir de 0.

<details><summary>Réponse</summary>

```yaml
    - name: Deuxième groupe du premier compte
      ansible.builtin.debug:
        msg: "{{ comptes[0].groupes[1] }}"
```

```text
TASK [Deuxième groupe du premier compte] ***************************************
ok: [db1.lab] => {
    "msg": "docker"
}
```

`comptes[0]` est le dict de `lea`, `.groupes` sa liste, `[1]` le deuxième
élément de cette liste.

</details>

## 📚 Exercice 3 : une clé qui contient un tiret

Remplacez le contenu de `lab.yml` :

```yaml
---
- name: Lire une clé avec un tiret
  hosts: db1.lab
  gather_facts: false
  vars:
    limites:
      max-conn: 100
      timeout: 30
  tasks:
    - name: Afficher le timeout
      ansible.builtin.debug:
        msg: "timeout = {{ limites.timeout }}"

    - name: Afficher max-conn
      ansible.builtin.debug:
        msg: "max-conn = {{ limites.max-conn }}"
```

**Lancez** le playbook. La première tâche affiche `timeout = 30`, la seconde
échoue :

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'max'
```

Jinja2 a lu `limites.max-conn` comme `limites.max` moins `conn`. La clé `max`
n'existe pas. Corrigez la seconde tâche pour qu'elle affiche `max-conn = 100`.

<details><summary>Réponse</summary>

```yaml
        msg: "max-conn = {{ limites['max-conn'] }}"
```

La notation par crochets prend le nom de la clé comme une chaîne : tiret,
espace ou chiffre en tête n'y posent aucun problème. Elle accepte aussi une
variable, `limites[nom_de_cle]`, quand la clé n'est connue qu'à l'exécution.
La notation pointée reste la plus lisible pour une clé simple.

</details>

## 📚 Exercice 4 : filtrer une liste de dicts

Reprenez la liste `comptes` de l'exercice 2 dans `lab.yml`, et remplacez les
tâches par celle-ci :

```yaml
    - name: Noms des comptes du groupe ops
      ansible.builtin.debug:
        msg: "{{ comptes | selectattr('groupes', 'contains', 'ops') | map(attribute='nom') }}"
```

`selectattr('groupes', 'contains', 'ops')` garde les dicts dont le champ
`groupes` contient `ops`. `map(attribute='nom')` ne garde de chacun que son
champ `nom`.

**Avant de lancer**, prédisez la liste affichée.

<details><summary>Réponse</summary>

```text
TASK [Noms des comptes du groupe ops] ******************************************
ok: [db1.lab] => {
    "msg": [
        "omar",
        "ines"
    ]
}
```

</details>

Ajoutez maintenant une tâche qui affiche **les noms des comptes dont le shell
est `/bin/bash`**. Le test Jinja2 qui compare un champ à une valeur s'appelle
`equalto`. Lancez d'abord la tâche sans `map`, pour voir ce que `selectattr`
garde, puis ajoutez `map`.

<details><summary>Réponse</summary>

```yaml
    - name: Noms des comptes en bash
      ansible.builtin.debug:
        msg: "{{ comptes | selectattr('shell', 'equalto', '/bin/bash') | map(attribute='nom') }}"
```

Sans `map`, la tâche affiche les deux dicts complets de `lea` et `ines`. Avec
`map`, il ne reste que leurs noms :

```text
ok: [db1.lab] => {
    "msg": [
        "lea",
        "ines"
    ]
}
```

</details>

## 📚 Exercice 5 : écrire un fichier avec `{% for %}`

Une boucle Jinja2 dans le `content:` d'une tâche `copy` écrit une ligne par
élément. Remplacez le contenu de `lab.yml` par un play qui garde la liste
`comptes`, ajoute `become: true` au niveau du play, et porte cette tâche :

```yaml
    - name: Écrire la liste des comptes
      ansible.builtin.copy:
        dest: /tmp/tc-comptes.txt
        mode: "0644"
        content: |
          {% for c in comptes %}
          {{ c.nom }}={{ c.shell }}
          {% endfor %}
```

`{% ... %}` exécute une instruction, ici la boucle. `{{ ... }}` affiche une
valeur. Avec `become: true`, le fichier appartient à root, comme celui du
challenge. Dans `/tmp`, seul son propriétaire ou root peut le supprimer :
c'est pourquoi le nettoyage passe par `-b`.

**Avant de lancer**, prédisez combien de lignes contiendra
`/tmp/tc-comptes.txt`. Lancez le playbook, puis lisez le fichier :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/tc-comptes.txt"
```

<details><summary>Réponse</summary>

```text
db1.lab | CHANGED | rc=0 >>
lea=/bin/bash
omar=/bin/sh
ines=/bin/bash
```

Trois lignes, sans ligne vide. Les lignes `{% for %}` et `{% endfor %}`
n'écrivent rien : Ansible supprime le saut de ligne qui suit une instruction
Jinja2.

</details>

Relancez le playbook. La tâche affiche `ok` et le `PLAY RECAP` `changed=0` :
le fichier a déjà le contenu demandé, `copy` ne le réécrit pas.

## 📚 Exercice 6 : le piège du mauvais niveau

Créez un second playbook, `labs/ecrire-code/types-collections/piege.yml` :

```yaml
---
- name: Le piège du mauvais niveau
  hosts: db1.lab
  gather_facts: false
  vars:
    sites:
      - nom: boutique
        port: 443
        tls:
          actif: true
          certificat: /etc/pki/tls/certs/boutique.crt
  tasks:
    - name: Afficher le certificat
      ansible.builtin.debug:
        msg: "{{ sites[0].certificat }}"
```

```bash
ansible-playbook labs/ecrire-code/types-collections/piege.yml
```

La tâche échoue :

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'certificat'
```

Le message dit que le dict lu n'a pas de clé `certificat`. Pour voir ce qu'il
contient vraiment, ajoutez **avant** la tâche fautive une tâche `debug` avec
`var: sites[0]` au lieu de `msg:`, et relancez.

<details><summary>Réponse</summary>

```text
TASK [Afficher la structure du premier site] ***********************************
ok: [db1.lab] => {
    "sites[0]": {
        "nom": "boutique",
        "port": 443,
        "tls": {
            "actif": true,
            "certificat": "/etc/pki/tls/certs/boutique.crt"
        }
    }
}
```

`certificat` est sous `tls`. L'accès correct est
`{{ sites[0].tls.certificat }}`, qui affiche
`/etc/pki/tls/certs/boutique.crt`.

</details>

## 🧹 Nettoyage

Retirez le fichier posé sur db1.lab par l'exercice 5 :

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/tc-comptes.txt state=absent"
```

Puis supprimez vos deux playbooks d'essai :

```bash
rm labs/ecrire-code/types-collections/lab.yml labs/ecrire-code/types-collections/piege.yml
```

## 🔍 Observations à noter

- La **liste de dicts** décrit un parc : comptes, services, paquets.
- `loop_control: label:` garde une sortie lisible quand `item` est un dict.
- Notation pointée par défaut, **crochets** pour une clé à tiret ou une clé
  dans une variable.
- `selectattr` garde des éléments, `map(attribute=...)` en extrait un champ.
- `debug: var:` montre la structure réelle avant d'écrire un accès imbriqué.

## 🤔 Questions de réflexion

1. Une liste de 200 services porte un champ `tags`. Vous voulez ceux dont
   `tags` contient à la fois `backend` et `production`. Comment écrivez-vous
   ce filtre ?

   <details><summary>Réponse</summary>

   En enchaînant deux `selectattr` : le second filtre ce que le premier a
   gardé.
   `services | selectattr('tags', 'contains', 'backend') | selectattr('tags', 'contains', 'production')`.

   </details>

2. Comment lire `reglages.port` sans erreur quand la clé `port` peut manquer ?

   <details><summary>Réponse</summary>

   Avec le filtre `default` : `{{ reglages.port | default(8080) }}` affiche
   `8080` si la clé manque. Sans lui, la tâche échoue avec
   `object of type 'dict' has no attribute 'port'`, comme à l'exercice 6.

   </details>

3. Pour décrire 50 utilisateurs et leurs droits, choisiriez-vous un dict de
   dicts (`users: {alice: {...}, bob: {...}}`) ou une liste de dicts
   (`users: [{name: alice, ...}, {name: bob, ...}]`) ?

   <details><summary>Réponse</summary>

   La liste de dicts se parcourt directement avec `loop:`, se filtre avec
   `selectattr` et garde l'ordre d'écriture. Le dict de dicts donne un accès
   direct par nom (`users.alice`) et interdit les doublons, mais il faut
   `dict2items` pour boucler dessus. On choisit la liste quand on traite tout
   le parc, le dict quand on cherche souvent un élément par sa clé.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`combine`** : fusionner deux dicts, par exemple une configuration de base
  et ses surcharges par environnement
  (`app_defaults | combine(app_overrides, recursive=True)`).
- **`dict2items`** et **`items2dict`** : convertir un dict en liste de dicts
  pour boucler dessus, et inversement.
- **`json_query`** : extraire des données d'un JSON volumineux, comme la
  réponse d'un module `uri`. Ce filtre vient de la collection
  `community.general`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/types-collections/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie notamment les noms de modules complets
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
