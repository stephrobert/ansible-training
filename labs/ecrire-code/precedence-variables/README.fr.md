# Précédence des variables : les 22 niveaux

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

🔗 [**Précédence des variables Ansible (les 22 niveaux officiels)**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/precedence-variables/)

Quand la même variable est définie à plusieurs endroits, Ansible garde celle
du niveau le plus haut. L'ordre complet est dans la documentation Ansible,
[« Understanding variable precedence »](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence).
Voici les niveaux que ce lab manipule, du plus faible au plus fort :

| Niveau | Source |
| --- | --- |
| 5 | `group_vars/all` à côté du playbook |
| 7 | `group_vars/<groupe>` à côté du playbook |
| 10 | `host_vars/<hôte>` à côté du playbook |
| 12 | `vars:` du play |
| 14 | `vars_files:` du play |
| 18 | `include_vars` |
| 19 | `set_fact` et variables enregistrées par `register` |
| 22 | `--extra-vars`, qui l'emporte sur tout |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Prédire** la valeur retenue entre `group_vars/` et `host_vars/`.
2. **Lire** avec `ansible-inventory` la valeur que l'inventaire donne à une
   variable.
3. **Montrer** que le niveau l'emporte sur l'ordre d'exécution des tâches.
4. **Compléter** un dict sans le remplacer, avec le filtre `combine`.
5. **Savoir** ce que `-vvv` dit des fichiers de variables, et ce qu'il ne dit
   pas.

## 🔧 Préparation

Tous les exercices visent **db1.lab**, membre du groupe `dbservers`, et n'y
écrivent rien : ils affichent des valeurs avec `debug`. Placez-vous à la racine
du dépôt, vérifiez que la machine répond, puis créez le dossier de travail du
cours :

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/precedence-variables/essai/group_vars
mkdir -p labs/ecrire-code/precedence-variables/essai/host_vars
mkdir -p labs/ecrire-code/precedence-variables/essai/vars
```

Les `group_vars/` et `host_vars/` posés dans `essai/` sont lus parce qu'ils
sont à côté du playbook. Ils ne touchent pas l'inventaire du dépôt.

## 📚 Exercice 1 : groupe contre hôte

Créez `labs/ecrire-code/precedence-variables/essai/group_vars/all.yml` :

```yaml
---
origine: "group_vars/all"
```

Créez de la même façon `essai/group_vars/dbservers.yml`, avec la valeur
`"group_vars/dbservers"`, et `essai/host_vars/db1.lab.yml`, avec la valeur
`"host_vars/db1.lab"`. Créez enfin le playbook `essai/inventaire.yml` :

```yaml
---
- name: Qui gagne côté inventaire
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Afficher origine
      ansible.builtin.debug:
        var: origine
```

**Avant de lancer**, prédisez la valeur affichée.

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/inventaire.yml
```

<details><summary>Réponse</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "host_vars/db1.lab"
}
```

Du plus général au plus précis : `all` (5), puis le groupe (7), puis l'hôte
(10). La valeur la plus précise gagne.

</details>

Supprimez `essai/host_vars/db1.lab.yml`, puis relancez. Quelle valeur
s'affiche maintenant ?

<details><summary>Réponse</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "group_vars/dbservers"
}
```

Sans fichier d'hôte, c'est le groupe `dbservers` qui gagne sur `all`.
Recréez `essai/host_vars/db1.lab.yml` avant de continuer.

</details>

## 📚 Exercice 2 : demander à l'inventaire

`ansible-inventory` affiche les variables que l'inventaire donne à un hôte,
sans lancer de playbook. Sa sortie est longue : elle contient aussi les
variables communes du dépôt (`lab_domain`, `lab_timezone`…) et les facts
gardés en cache. On la filtre avec `grep` :

```bash
ansible-inventory --host db1.lab | grep origine
```

La commande n'affiche rien : `ansible-inventory` ne lit que l'inventaire du
dépôt, et vos fichiers sont à côté du playbook. L'option `--playbook-dir` lui
indique où les trouver :

```bash
ansible-inventory --host db1.lab \
  --playbook-dir labs/ecrire-code/precedence-variables/essai | grep origine
```

<details><summary>Réponse</summary>

```text
    "origine": "host_vars/db1.lab"
```

La commande donne la valeur que l'inventaire retient, `host_vars/db1.lab`. Elle
ne voit ni les `vars:` d'un play, ni `set_fact`, ni `--extra-vars` : pour
ceux-là, il faut un `debug` dans le play.

</details>

## 📚 Exercice 3 : le play contre l'inventaire

Créez `essai/play.yml`, une copie de `essai/inventaire.yml` à laquelle vous
ajoutez un bloc `vars:` qui donne à `origine` la valeur `"vars du play"`.
**Avant de lancer**, prédisez : le fichier d'hôte (10) ou le play (12) ?

<details><summary>Réponse</summary>

```yaml
  vars:
    origine: "vars du play"
```

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "vars du play"
}
```

Tout l'inventaire, hôte compris, reste sous le niveau 12. Une valeur écrite
dans les `vars:` du play masque donc toutes les valeurs de l'inventaire.

</details>

## 📚 Exercice 4 : le niveau contre l'ordre

Créez le fichier `essai/vars/tardif.yml` :

```yaml
---
origine: "include_vars"
```

Puis le playbook `essai/ordre.yml` :

```yaml
---
- name: Le niveau contre l'ordre
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Poser origine par set_fact
      ansible.builtin.set_fact:
        origine: "set_fact"

    - name: Charger un fichier après coup
      ansible.builtin.include_vars:
        file: vars/tardif.yml

    - name: Afficher origine
      ansible.builtin.debug:
        var: origine
```

Le fichier est chargé **après** le `set_fact`. **Avant de lancer**, prédisez :
la dernière valeur posée gagne-t-elle ?

<details><summary>Réponse</summary>

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "set_fact"
}
```

Non. `set_fact` est au niveau 19, `include_vars` au niveau 18. La tâche
`include_vars` réussit, mais sa valeur reste en dessous. L'ordre des tâches
ne décide pas, le niveau si.

</details>

Relancez le même playbook en passant `origine=extra-vars` sur la ligne de
commande. Écrivez la commande vous-même.

<details><summary>Réponse</summary>

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/ordre.yml \
  --extra-vars "origine=extra-vars"
```

```text
TASK [Afficher origine] ********************************************************
ok: [db1.lab] => {
    "origine": "extra-vars"
}
```

La tâche `set_fact` affiche `ok` sans erreur, mais ne change rien :
`--extra-vars` (22) est au-dessus de `set_fact` (19). Aucune tâche du
playbook ne peut changer une variable passée en ligne de commande.

</details>

## 📚 Exercice 5 : un dict se remplace en entier

Ajoutez à `essai/group_vars/dbservers.yml` un dict qui décrit la sauvegarde
de la base :

```yaml
sauvegarde:
  heure: "02:00"
  retention: 7
  cible: /srv/backup
```

Créez `essai/dict.yml`, qui ne veut changer que la rétention :

```yaml
---
- name: Changer la rétention
  hosts: db1.lab
  gather_facts: false
  vars:
    sauvegarde:
      retention: 30
  tasks:
    - name: Afficher sauvegarde
      ansible.builtin.debug:
        var: sauvegarde
```

**Avant de lancer**, prédisez les clés du dict affiché.

<details><summary>Réponse</summary>

```text
TASK [Afficher sauvegarde] *****************************************************
ok: [db1.lab] => {
    "sauvegarde": {
        "retention": 30
    }
}
```

Il ne reste que `retention`. Le dict du play a remplacé celui du groupe en
entier : Ansible ne fusionne pas les dicts de deux niveaux, il garde celui du
niveau le plus haut.

</details>

Pour compléter un dict au lieu de le remplacer, on part d'un dict de base
et on lui ajoute des clés avec le filtre `combine`. Dans
`essai/group_vars/dbservers.yml`, renommez `sauvegarde` en
`sauvegarde_base`. Dans `essai/dict.yml`, remplacez le bloc `vars:` par :

```yaml
  vars:
    sauvegarde: "{{ sauvegarde_base | combine({'retention': 30}) }}"
```

Lancez et lisez le dict affiché.

<details><summary>Réponse</summary>

```text
TASK [Afficher sauvegarde] *****************************************************
ok: [db1.lab] => {
    "sauvegarde": {
        "cible": "/srv/backup",
        "heure": "02:00",
        "retention": 30
    }
}
```

Les trois clés sont là, et seule `retention` a changé. Le nom doit différer :
une variable qui se lit elle-même, `sauvegarde: "{{ sauvegarde | combine(…) }}"`,
fait échouer la tâche sur `Recursive loop detected in template`.

</details>

## 📚 Exercice 6 : ce que dit `-vvv`

Relancez `essai/play.yml` avec `-vvv` et cherchez le mot `vars_file` dans la
sortie :

```bash
ansible-playbook labs/ecrire-code/precedence-variables/essai/play.yml -vvv
```

Il n'apparaît pas : ce play ne charge aucun fichier par `vars_files:`.
Créez `essai/vars/journal.yml`, qui contient une seule ligne,
`journal_niveau: info`. Ajoutez à `essai/play.yml` un `vars_files:` qui charge
ce fichier, relancez avec `-vvv` et cherchez à nouveau.

<details><summary>Réponse</summary>

```text
Read `vars_file` '/…/labs/ecrire-code/precedence-variables/essai/vars/journal.yml'.
```

`-vvv` dit quels fichiers `vars_files:` ont été lus. Il ne dit pas d'où vient
la valeur finale d'une variable : aucune ligne ne relie `origine` à sa source.
Pour cela, on combine trois outils : `ansible-inventory --host` pour le côté
inventaire, un `debug` dans le play pour la valeur finale, et la table des
niveaux pour comprendre l'écart.

</details>

## 🧹 Nettoyage

Les exercices n'ont rien écrit sur db1.lab. Supprimez le dossier de travail du
cours :

```bash
rm -r labs/ecrire-code/precedence-variables/essai
```

## 🔍 Observations à noter

- Dans l'inventaire, l'hôte (10) l'emporte sur le groupe (7), qui l'emporte
  sur `all` (5). Tout l'inventaire reste sous les `vars:` du play (12).
- `ansible-inventory --host` montre la valeur de l'inventaire. Avec des
  `group_vars/` à côté du playbook, il lui faut `--playbook-dir`.
- Le niveau décide, pas l'ordre des tâches : un `include_vars` (18) joué
  après un `set_fact` (19) ne le remplace pas.
- Rien ne change une variable passée par `--extra-vars` (22).
- Un dict d'un niveau plus haut remplace le dict entier. `combine` le
  complète, à condition de partir d'une variable d'un autre nom.

## 🤔 Questions de réflexion

1. Un collègue a posé `origine` dans `host_vars/db1.lab.yml` et ne comprend
   pas pourquoi le playbook affiche une autre valeur. Quelles sont vos deux
   premières vérifications ?

   <details><summary>Réponse</summary>

   `ansible-inventory --host db1.lab`, avec `--playbook-dir` si les fichiers
   sont à côté du playbook, pour voir si l'inventaire donne bien sa valeur.
   Puis chercher la variable dans le play : `vars:`, `vars_files:`,
   `set_fact`, `include_vars` et la ligne de commande sont tous au-dessus du
   niveau 10.

   </details>

2. Pourquoi `--extra-vars` est-il le bon outil pour une surcharge ponctuelle,
   et un mauvais outil pour un réglage permanent ?

   <details><summary>Réponse</summary>

   Il gagne sur tout sans modifier le dépôt : c'est ce qu'on veut pour un run
   d'urgence. Pour un réglage permanent, cette force devient un défaut : la
   valeur vit sur une ligne de commande, hors du dépôt, et aucun niveau ne
   peut plus la corriger.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Rôles** : `roles/<rôle>/defaults/main.yml` est au niveau 2, le plus
  faible, fait pour être surchargé. `roles/<rôle>/vars/main.yml` est au
  niveau 15, au-dessus de `vars_files:`.
- **`vars_prompt`** (niveau 13) : une valeur demandée au lancement du
  playbook.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/precedence-variables/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie notamment les noms de modules complets
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
