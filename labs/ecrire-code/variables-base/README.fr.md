# Variables : déclaration et portées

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
> Le détail est dans le [README racine](../../../README.fr.md#installation).

## 🧠 Rappel

🔗 [**Variables Ansible : déclaration, portées et override par --extra-vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/variables-base/)

Une variable se déclare dans le play (`vars:`), dans un fichier chargé par le
play (`vars_files:`), dans l'inventaire (`group_vars/`, `host_vars/`) ou sur
la ligne de commande (`--extra-vars`). Quand la même variable existe à
plusieurs endroits, Ansible garde celle du niveau le plus haut : `vars:` du
play est au niveau 12, `vars_files:` au niveau 14, `--extra-vars` au
niveau 22, le plus haut de tous.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Lire** l'erreur d'une variable utilisée hors de son play.
2. **Charger** un fichier de variables avec `vars_files:` et repérer un
   chemin faux.
3. **Surcharger** une valeur avec `--extra-vars`, en texte ou en JSON.
4. **Passer** un fichier entier de surcharges avec `--extra-vars "@fichier"`.
5. **Repérer** une valeur YAML lue dans un autre type que prévu.

## 🔧 Préparation

Tous les exercices visent **db1.lab** et n'y écrivent rien : ils affichent des
valeurs avec `debug`. Placez-vous à la racine du dépôt, vérifiez que la
machine répond, puis créez le dossier de travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/variables-base/essai/vars
```

## 📚 Exercice 1 : une variable n'existe que dans son play

Créez `labs/ecrire-code/variables-base/essai/portee.yml` :

```yaml
---
- name: Premier play
  hosts: db1.lab
  gather_facts: false
  vars:
    wiki_nom: "wiki-equipe"
    wiki_port: 8090
  tasks:
    - name: Afficher le wiki
      ansible.builtin.debug:
        msg: "{{ wiki_nom }} écoute sur {{ wiki_port }}"

- name: Second play
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Relire le nom du wiki
      ansible.builtin.debug:
        msg: "{{ wiki_nom }}"
```

**Avant de lancer**, prédisez ce qu'affiche chacun des deux plays.

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/portee.yml
```

<details><summary>Réponse</summary>

```text
TASK [Afficher le wiki] ********************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe écoute sur 8090"
}

TASK [Relire le nom du wiki] ***************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'wiki_nom' is undefined
```

Le premier play affiche ses deux variables. Le second échoue sur
`'wiki_nom' is undefined` : les `vars:` d'un play s'arrêtent à la fin de ce
play. Pour partager une valeur entre plusieurs plays, on la met dans
l'inventaire (`group_vars/`, `host_vars/`) ou dans un fichier que chaque play
charge.

</details>

## 📚 Exercice 2 : charger un fichier avec `vars_files:`

Créez le fichier de variables
`labs/ecrire-code/variables-base/essai/vars/wiki.yml` :

```yaml
---
wiki_racine: /srv/wiki
wiki_workers: 4
```

Créez ensuite `labs/ecrire-code/variables-base/essai/fichier.yml` :

```yaml
---
- name: Charger un fichier de variables
  hosts: db1.lab
  gather_facts: false
  vars:
    wiki_nom: "wiki-equipe"
  tasks:
    - name: Afficher les réglages
      ansible.builtin.debug:
        msg: "{{ wiki_nom }} : racine {{ wiki_racine }}, {{ wiki_workers }} workers"

    - name: Type de wiki_workers
      ansible.builtin.debug:
        msg: "wiki_workers est de type {{ wiki_workers | type_debug }}"
```

Ce play ne charge pas encore `vars/wiki.yml`. Ajoutez au play, au même niveau
que `vars:`, le bloc qui le charge, puis lancez :

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml
```

<details><summary>Réponse</summary>

```yaml
  vars_files:
    - vars/wiki.yml
```

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 4 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

Le chemin `vars/wiki.yml` part du dossier du playbook, `essai/`, et non du
dossier où vous lancez la commande. Le filtre `type_debug` donne le type que
YAML a lu : `4` sans guillemets est un entier.

</details>

Faites maintenant une faute de frappe : remplacez `vars/wiki.yml` par
`vars/wikis.yml` dans le play. **Avant de lancer**, prédisez à quel moment
Ansible va se plaindre : au chargement du play, ou plus tard ?

<details><summary>Réponse</summary>

```text
TASK [Afficher les réglages] ***************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': 'wiki_racine' is undefined
```

Ansible ne signale pas le fichier absent. Le play démarre, et c'est la
première tâche qui lit une variable du fichier qui échoue, sur
`'wiki_racine' is undefined`. Devant ce message, vérifiez d'abord le chemin
du `vars_files:`. Relancez avec `-vvv` : quand le fichier est lu, la sortie
contient une ligne `Read `vars_file` '…/essai/vars/wiki.yml'`. Avec le chemin
faux, cette ligne n'apparaît pas.

</details>

Remettez `vars/wiki.yml` dans le play avant de continuer.

## 📚 Exercice 3 : surcharger avec `--extra-vars`

Lancez le playbook en forçant le nombre de workers :

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars "wiki_workers=8"
```

**Avant de lancer**, prédisez les deux lignes affichées : la valeur de
`wiki_workers`, et son type.

<details><summary>Réponse</summary>

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 8 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type str"
}
```

La valeur `8` gagne sur le `4` du fichier : `--extra-vars` est au niveau 22,
au-dessus de `vars_files:` (14). Mais elle arrive comme du texte (`str`).
Écrite en `clé=valeur`, une variable de la ligne de commande est toujours une
chaîne, même quand elle ressemble à un nombre.

</details>

Relancez en passant la même valeur en JSON, pour qu'elle reste un entier.
Le JSON s'entoure d'apostrophes, parce qu'il contient des guillemets :

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars '{"wiki_workers": 8}'
```

<details><summary>Réponse</summary>

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki, 8 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

En JSON, `8` sans guillemets est un nombre. Le type compte dès qu'une tâche
compare ou calcule : une comparaison `wiki_workers > 4` échoue sur une chaîne.

</details>

## 📚 Exercice 4 : un fichier entier de surcharges

En cas d'incident, on veut changer plusieurs réglages d'un coup sans toucher au
playbook ni à `vars/wiki.yml`. Créez
`labs/ecrire-code/variables-base/essai/vars/urgence.yml` :

```yaml
---
wiki_workers: 12
wiki_racine: /srv/wiki-secours
```

Lancez `essai/fichier.yml` en passant ce fichier à `--extra-vars`. Un nom de
fichier se passe précédé de `@`. Écrivez la commande vous-même.

<details><summary>Réponse</summary>

```bash
ansible-playbook labs/ecrire-code/variables-base/essai/fichier.yml \
  --extra-vars "@labs/ecrire-code/variables-base/essai/vars/urgence.yml"
```

```text
TASK [Afficher les réglages] ***************************************************
ok: [db1.lab] => {
    "msg": "wiki-equipe : racine /srv/wiki-secours, 12 workers"
}

TASK [Type de wiki_workers] ****************************************************
ok: [db1.lab] => {
    "msg": "wiki_workers est de type int"
}
```

Les deux valeurs du fichier d'urgence gagnent, et `wiki_workers` reste un
entier : un fichier YAML garde ses types. Le chemin après `@` part du dossier
où vous lancez la commande, pas du playbook.

</details>

## 📚 Exercice 5 : une valeur lue dans le mauvais type

Ajoutez deux lignes à la fin de `essai/vars/wiki.yml` :

```yaml
wiki_id: 0042
wiki_public: yes
```

Ajoutez à `essai/fichier.yml` une tâche `debug` qui affiche la valeur et le
type de `wiki_id`, puis une autre pour `wiki_public`, sur le modèle de la
tâche « Type de wiki_workers ». **Avant de lancer**, prédisez ce que vous
allez lire.

<details><summary>Réponse</summary>

```yaml
    - name: Valeur et type de wiki_id
      ansible.builtin.debug:
        msg: "wiki_id = {{ wiki_id }} ({{ wiki_id | type_debug }})"

    - name: Valeur et type de wiki_public
      ansible.builtin.debug:
        msg: "wiki_public = {{ wiki_public }} ({{ wiki_public | type_debug }})"
```

```text
TASK [Valeur et type de wiki_id] ***********************************************
ok: [db1.lab] => {
    "msg": "wiki_id = 34 (int)"
}

TASK [Valeur et type de wiki_public] *******************************************
ok: [db1.lab] => {
    "msg": "wiki_public = True (bool)"
}
```

Ansible lit le YAML selon la version 1.1 de la norme. Un nombre qui commence
par `0` y est lu en octal : `0042` devient l'entier 34, et non 42. Le mot
`yes` y est un booléen, comme `no`, `on` et `off`.

</details>

Corrigez le fichier pour obtenir la chaîne `0042` et la chaîne `yes`, puis
relancez.

<details><summary>Réponse</summary>

```yaml
wiki_id: "0042"
wiki_public: "yes"
```

```text
TASK [Valeur et type de wiki_id] ***********************************************
ok: [db1.lab] => {
    "msg": "wiki_id = 0042 (str)"
}

TASK [Valeur et type de wiki_public] *******************************************
ok: [db1.lab] => {
    "msg": "wiki_public = yes (str)"
}
```

Les guillemets forcent une chaîne. Pour un vrai booléen, écrivez `true` ou
`false`, qui ne laissent aucun doute.

</details>

## 🧹 Nettoyage

Les exercices n'ont rien écrit sur db1.lab. Supprimez le dossier de travail du
cours :

```bash
rm -r labs/ecrire-code/variables-base/essai
```

## 🔍 Observations à noter

- Les `vars:` d'un play s'arrêtent à la fin du play.
- Le chemin d'un `vars_files:` part du dossier du playbook. Un fichier absent
  ne déclenche aucune erreur : seule la tâche qui lit la variable échoue.
- `--extra-vars "clé=valeur"` donne toujours du texte. Le JSON et le fichier
  `@…` gardent les types.
- `0042` sans guillemets vaut 34, `yes` vaut `True`. `type_debug` montre le
  type réellement lu.

## 🤔 Questions de réflexion

1. Un opérateur doit forcer `wiki_workers` à 16 pendant un incident, sans
   modifier le dépôt. Quelle commande lui donnez-vous, et pourquoi ce choix
   plutôt qu'une modification de `vars/wiki.yml` ?

   <details><summary>Réponse</summary>

   `--extra-vars '{"wiki_workers": 16}'`, ou un fichier passé par `@`. La
   ligne de commande est au niveau 22 : rien ne peut la contredire, et le
   dépôt reste tel qu'il est. Modifier `vars/wiki.yml` pour un run, c'est
   risquer d'oublier de revenir en arrière.

   </details>

2. `wiki_racine` est définie à la fois dans les `vars:` du play et dans
   `vars/wiki.yml`. Laquelle des deux valeurs s'applique ?

   <details><summary>Réponse</summary>

   Celle de `vars/wiki.yml` : `vars_files:` (niveau 14) est au-dessus des
   `vars:` du play (niveau 12), même si `vars:` est écrit dans le play. Le
   lab `precedence-variables` mesure ce cas en détail.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`include_vars:`** : une tâche qui charge un fichier de variables pendant
  l'exécution, par exemple selon la distribution détectée. Elle est au
  niveau 18, au-dessus de `vars_files:`.
- **`set_fact:`** : une tâche qui crée ou change une variable pour l'hôte en
  cours, pendant le play. Elle est au niveau 19.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/variables-base/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie notamment les noms de modules complets
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
