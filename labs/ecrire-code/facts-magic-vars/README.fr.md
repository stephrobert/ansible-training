# Facts et magic vars : ansible_facts, hostvars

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

🔗 [**Facts et magic vars Ansible : ansible_facts, gather_subset, hostvars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/facts-magic-vars/)

Au début de chaque play, Ansible lance le module `setup` sur les machines
ciblées et range leurs réponses dans le dictionnaire `ansible_facts` :
distribution, adresse IP, mémoire. Les **magic vars** viennent d'Ansible
lui-même, à partir de l'inventaire et du play : `inventory_hostname`,
`groups`, `hostvars`. Elles existent même sans collecte.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Afficher** les facts d'une machine avec le module `setup` et son filtre.
2. **Lire** un fact avec `ansible_facts['...']` et reconnaître l'ancienne
   écriture.
3. **Utiliser** `inventory_hostname` et `groups`.
4. **Lire** les facts d'une autre machine avec `hostvars`, et réparer le
   playbook qui échoue faute de collecte.
5. **Limiter** la collecte avec `gather_subset:`.
6. **Prévoir** ce que change `gather_facts: false`, avec et sans cache.
7. **Distinguer** `ansible_play_batch` et `ansible_play_hosts`.

## 🔧 Préparation

Les exercices visent **web1.lab**, **web2.lab** et **db1.lab**, et n'y
écrivent rien : ils affichent des valeurs avec `debug`. Placez-vous à la
racine du dépôt, vérifiez que les machines répondent, puis créez le dossier de
travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible web1.lab:web2.lab:db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/facts-magic-vars/essai
```

Le `ansible.cfg` du dépôt garde les facts **en cache pendant 2 heures**
(`gathering = smart` et `fact_caching = jsonfile`). Tant que le cache est
valable, Ansible ne recollecte pas, et la tâche `Gathering Facts` n'apparaît
pas dans la sortie. L'option `--flush-cache` vide le cache au lancement :
plusieurs exercices s'en servent pour partir de zéro.

## 📚 Exercice 1 : ce que la machine répond

Affichez les facts de web1 dont le nom commence par `ansible_distribution` :

```bash
ansible web1.lab -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

**Avant de lancer**, prédisez une chose : `ansible_distribution_version`
sera-t-il un nombre ou une chaîne ?

<details><summary>Réponse</summary>

```text
web1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_distribution": "AlmaLinux",
        "ansible_distribution_file_parsed": true,
        "ansible_distribution_file_path": "/etc/redhat-release",
        "ansible_distribution_file_variety": "RedHat",
        "ansible_distribution_major_version": "9",
        "ansible_distribution_release": "Chartreuse Bobcat",
        "ansible_distribution_version": "9.9"
    },
    "changed": false
}
```

`"9.9"` est entre guillemets : c'est une chaîne. Pour comparer des versions,
on utilise le test `version`, ou `distribution_major_version` converti avec
`| int`.

</details>

Affichez maintenant les facts dont le nom commence par `ansible_mem`. Écrivez
la commande vous-même.

<details><summary>Réponse</summary>

```bash
ansible web1.lab -m ansible.builtin.setup -a "filter=ansible_mem*"
```

```text
web1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_memfree_mb": 450,
        "ansible_memory_mb": {
            ...
        },
        "ansible_memtotal_mb": 950
    },
    "changed": false
}
```

La mémoire totale est `ansible_memtotal_mb`, un entier en Mo. La mémoire libre
change d'une exécution à l'autre.

</details>

## 📚 Exercice 2 : lire un fact dans un playbook

Créez `labs/ecrire-code/facts-magic-vars/essai/facts.yml` :

```yaml
---
- name: Lire les facts de web1
  hosts: web1.lab
  tasks:
    - name: Afficher quelques facts
      ansible.builtin.debug:
        msg:
          - "systeme : {{ ansible_facts['distribution'] }} {{ ansible_facts['distribution_version'] }}"
          - "noyau : {{ ansible_facts['kernel'] }}"
          - "processeurs : {{ ansible_facts['processor_vcpus'] }}"
          - "adresse : {{ ansible_facts['default_ipv4']['address'] }}"
          - "memoire : ??? Mo"
```

Dans un playbook, un fact se lit **sans le préfixe `ansible_`**, comme une clé
de `ansible_facts`. Remplacez `???` par l'expression qui affiche la mémoire
totale vue à l'exercice 1, puis lancez :

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/facts.yml --flush-cache
```

<details><summary>Réponse</summary>

```yaml
          - "memoire : {{ ansible_facts['memtotal_mb'] }} Mo"
```

```text
TASK [Gathering Facts] *********************************************************
ok: [web1.lab]

TASK [Afficher quelques facts] *************************************************
ok: [web1.lab] => {
    "msg": [
        "systeme : AlmaLinux 9.9",
        "noyau : 5.14.0-741.27.1.el9_9.x86_64",
        "processeurs : 1",
        "adresse : 10.10.20.12",
        "memoire : 950 Mo"
    ]
}
```

`default_ipv4` est lui-même un dictionnaire : on enchaîne les clés,
`['default_ipv4']['address']`.

</details>

Relancez la même commande **sans** `--flush-cache`. Quelle tâche disparaît ?

<details><summary>Réponse</summary>

`TASK [Gathering Facts]` n'apparaît plus, et le récapitulatif passe de `ok=2` à
`ok=1`. Les facts de web1 viennent du cache rempli au lancement précédent :
les valeurs affichées sont les mêmes.

</details>

Créez enfin `labs/ecrire-code/facts-magic-vars/essai/ancien.yml`, qui lit le
même fact avec l'ancienne écriture :

```yaml
---
- name: Ancienne forme des facts
  hosts: web1.lab
  tasks:
    - name: Afficher le système
      ansible.builtin.debug:
        msg: "systeme : {{ ansible_distribution }}"
```

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/ancien.yml
```

<details><summary>Réponse</summary>

```text
[DEPRECATION WARNING]: INJECT_FACTS_AS_VARS default to `True` is deprecated, top-level facts will not be auto injected after the change. This feature will be removed from ansible-core version 2.24.
...
Use `ansible_facts["fact_name"]` (no `ansible_` prefix) instead.

ok: [web1.lab] => {
    "msg": "systeme : AlmaLinux"
}
```

La valeur s'affiche, mais Ansible annonce le retrait de cette écriture en
ansible-core 2.24. Écrivez `ansible_facts['distribution']`.

</details>

## 📚 Exercice 3 : les magic vars

Créez `labs/ecrire-code/facts-magic-vars/essai/magiques.yml` :

```yaml
---
- name: Variables magiques
  hosts: dbservers
  tasks:
    - name: Deux noms pour la même machine
      ansible.builtin.debug:
        msg:
          - "inventaire : {{ inventory_hostname }}"
          - "machine : {{ ansible_facts['hostname'] }}"

    - name: Les groupes de l'inventaire
      ansible.builtin.debug:
        msg:
          - "dbservers : {{ groups['dbservers'] }}"
          - "nombre de dbservers : {{ groups['dbservers'] | length }}"
          - "nombre total : {{ groups['all'] | length }}"
```

**Avant de lancer**, prédisez les deux noms de la première tâche : sont-ils
identiques ?

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/magiques.yml
```

<details><summary>Réponse</summary>

```text
TASK [Deux noms pour la même machine] ******************************************
ok: [db1.lab] => {
    "msg": [
        "inventaire : db1.lab",
        "machine : db1"
    ]
}

TASK [Les groupes de l'inventaire] *********************************************
ok: [db1.lab] => {
    "msg": [
        "dbservers : ['db1.lab']",
        "nombre de dbservers : 1",
        "nombre total : 5"
    ]
}
```

`inventory_hostname` est le nom écrit dans l'inventaire, `db1.lab`. Le fact
`hostname` est le nom que la machine se donne, `db1`. C'est
`inventory_hostname` qui sert de clé dans `groups` et `hostvars`.

`groups['dbservers']` est une liste, et le filtre `length` la compte.

</details>

Le total vaut 5 alors que le lab compte quatre VM. Retrouvez le cinquième hôte
avec `ansible-inventory --graph`.

<details><summary>Réponse</summary>

```text
@all:
  |--@ungrouped:
  |--@local:
  |  |--localhost
  |--@control:
  |  |--control-node.lab
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
  ...
```

L'inventaire déclare aussi `localhost`, dans le groupe `local`. `groups['all']`
compte tous les hôtes de l'inventaire, même ceux que le play ne vise pas.

</details>

## 📚 Exercice 4 : les facts d'une autre machine

Créez `labs/ecrire-code/facts-magic-vars/essai/voisin.yml`. Le play tourne
sur web2 et veut afficher l'adresse de db1 :

```yaml
---
- name: Lire l'adresse d'une autre machine
  hosts: web2.lab
  tasks:
    - name: Adresse de db1
      ansible.builtin.debug:
        msg: "db1 répond sur {{ hostvars['db1.lab']['ansible_facts']['default_ipv4']['address'] }}"
```

**Avant de lancer**, prédisez le résultat avec un cache vide :

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/voisin.yml --flush-cache
```

<details><summary>Réponse</summary>

```text
TASK [Adresse de db1] **********************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'default_ipv4'
```

Le play ne vise que web2 : Ansible n'a collecté que les facts de web2.
`hostvars['db1.lab']` existe, mais ses `ansible_facts` sont vides, d'où
l'absence de `default_ipv4`.

</details>

Réparez le playbook : ajoutez **avant** le play existant un play qui vise
`db1.lab` et ne contient aucune tâche (`tasks: []`). Relancez avec
`--flush-cache`.

<details><summary>Réponse</summary>

```yaml
---
- name: Collecter les facts de db1
  hosts: db1.lab
  tasks: []

- name: Lire l'adresse d'une autre machine
  hosts: web2.lab
  tasks:
    - name: Adresse de db1
      ansible.builtin.debug:
        msg: "db1 répond sur {{ hostvars['db1.lab']['ansible_facts']['default_ipv4']['address'] }}"
```

```text
PLAY [Collecter les facts de db1] **********************************************

TASK [Gathering Facts] *********************************************************
ok: [db1.lab]

PLAY [Lire l'adresse d'une autre machine] **************************************

TASK [Gathering Facts] *********************************************************
ok: [web2.lab]

TASK [Adresse de db1] **********************************************************
ok: [web2.lab] => {
    "msg": "db1 répond sur 10.10.20.14"
}
```

Le premier play n'a pas de tâche, mais sa collecte a lieu : les facts de db1
sont maintenant dans `hostvars`, pour tout le reste du playbook.

</details>

Retirez le premier play que vous venez d'ajouter, puis relancez **sans**
`--flush-cache`. **Avant de lancer**, prédisez : la tâche échoue-t-elle comme
la première fois ?

<details><summary>Réponse</summary>

```text
TASK [Adresse de db1] **********************************************************
ok: [web2.lab] => {
    "msg": "db1 répond sur 10.10.20.14"
}
```

La tâche réussit : les facts de db1 viennent du cache, rempli au lancement
précédent. Le même playbook échouerait sur une autre machine, ou ici dans deux
heures. Un playbook qui lit `hostvars` doit collecter lui-même ce qu'il lit.
Testez-le avec `--flush-cache`.

</details>

## 📚 Exercice 5 : limiter la collecte avec `gather_subset:`

Créez `labs/ecrire-code/facts-magic-vars/essai/subset.yml` :

```yaml
---
- name: Limiter la collecte
  hosts: web1.lab
  gather_subset:
    - "!all"
    - "!min"
    - network
  tasks:
    - name: Ce qui a été collecté
      ansible.builtin.debug:
        msg:
          - "adresse : {{ ansible_facts['default_ipv4']['address'] | default('non collecté') }}"
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
          - "memoire : {{ ansible_facts['memtotal_mb'] | default('non collecté') }}"
```

Le filtre `default('non collecté')` affiche ce texte quand la valeur manque,
au lieu de faire échouer la tâche. **Avant de lancer**, prédisez lesquelles
des trois lignes afficheront « non collecté » :

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/subset.yml --flush-cache
```

<details><summary>Réponse</summary>

```text
TASK [Ce qui a été collecté] ***************************************************
ok: [web1.lab] => {
    "msg": [
        "adresse : 10.10.20.12",
        "systeme : AlmaLinux",
        "memoire : non collecté"
    ]
}
```

Seule la mémoire manque : elle appartient au sous-ensemble `hardware`.
L'adresse vient de `network`. La distribution est là aussi : la collecte de
`network` ramène quelques facts d'identité, comme la distribution, le noyau et
le nom de la machine.

</details>

Modifiez la liste de `gather_subset:` pour que la mémoire soit collectée elle
aussi, sans revenir à `all`, puis relancez avec `--flush-cache`.

<details><summary>Réponse</summary>

```yaml
  gather_subset:
    - "!all"
    - "!min"
    - network
    - hardware
```

```text
ok: [web1.lab] => {
    "msg": [
        "adresse : 10.10.20.12",
        "systeme : AlmaLinux",
        "memoire : 950"
    ]
}
```

</details>

## 📚 Exercice 6 : un play sans collecte

Créez `labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml` :

```yaml
---
- name: Play sans collecte
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Un fact et une variable magique
      ansible.builtin.debug:
        msg:
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
          - "inventaire : {{ inventory_hostname }}"
```

Lancez-le deux fois, d'abord sans option, puis avec `--flush-cache`. **Avant
de lancer**, prédisez les deux lignes de chaque lancement.

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/sans-facts.yml --flush-cache
```

<details><summary>Réponse</summary>

Premier lancement :

```text
ok: [web1.lab] => {
    "msg": [
        "systeme : AlmaLinux",
        "inventaire : web1.lab"
    ]
}
```

Second lancement, cache vidé :

```text
ok: [web1.lab] => {
    "msg": [
        "systeme : non collecté",
        "inventaire : web1.lab"
    ]
}
```

`gather_facts: false` empêche la collecte, mais pas la lecture du cache : le
premier lancement trouve la distribution collectée à l'exercice 5. Une fois
le cache vidé, le fact n'existe plus. `inventory_hostname` répond dans les
deux cas : une magic var ne dépend pas de la collecte.

</details>

## 📚 Exercice 7 : les hôtes de la vague et du play

Créez `labs/ecrire-code/facts-magic-vars/essai/vagues.yml`. `serial: 2` fait
jouer le play par vagues de deux machines :

```yaml
---
- name: Jouer par vagues de deux
  hosts: webservers:dbservers
  gather_facts: false
  serial: 2
  tasks:
    - name: Hôtes de la vague et du play
      ansible.builtin.debug:
        msg: "vague : {{ ansible_play_batch }} / play : {{ ansible_play_hosts }}"
```

**Avant de lancer**, prédisez ce qu'affiche db1, qui arrive dans la deuxième
vague.

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/essai/vagues.yml
```

<details><summary>Réponse</summary>

```text
TASK [Hôtes de la vague et du play] ********************************************
ok: [web1.lab] => {
    "msg": "vague : ['web1.lab', 'web2.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}
ok: [web2.lab] => {
    "msg": "vague : ['web1.lab', 'web2.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}

PLAY [Jouer par vagues de deux] ************************************************

TASK [Hôtes de la vague et du play] ********************************************
ok: [db1.lab] => {
    "msg": "vague : ['db1.lab'] / play : ['web1.lab', 'web2.lab', 'db1.lab']"
}
```

`ansible_play_batch` ne contient que la vague en cours. `ansible_play_hosts`
contient tous les hôtes du play, à chaque vague. L'ancienne variable
`play_hosts` correspond à `ansible_play_batch`, et elle est dépréciée.

</details>

## 🧹 Nettoyage

Les exercices n'ont rien écrit sur les machines. Supprimez le dossier de
travail du cours :

```bash
rm -r labs/ecrire-code/facts-magic-vars/essai
```

## 🔍 Observations à noter

- Un fact se lit `ansible_facts['nom']`, sans le préfixe `ansible_`.
  L'ancienne écriture `ansible_nom` affiche un avertissement de dépréciation.
- `inventory_hostname` est le nom de l'inventaire. `groups['groupe']` est une
  liste, que `length` compte.
- `hostvars['hôte']['ansible_facts']` n'est rempli que si cet hôte a été
  collecté, dans ce run ou dans le cache.
- Le cache de facts du dépôt dure 2 heures. `--flush-cache` le vide.
- `gather_subset:` réduit la collecte. `network` ramène l'adresse et quelques
  facts d'identité, `hardware` la mémoire.

## 🤔 Questions de réflexion

1. Un collègue vous dit : « mon playbook lit `hostvars['db1.lab']` et marche
   très bien chez moi ». Sur la CI, il échoue. Quelle est la cause la plus
   probable, et comment la reproduire chez lui ?

   <details><summary>Réponse</summary>

   Son playbook ne collecte pas les facts de db1, et il marche chez lui grâce
   au cache de facts. La CI part d'un cache vide. Il le reproduit avec
   `--flush-cache`, puis le corrige avec un premier play sur db1.

   </details>

2. Un play n'utilise que l'adresse IP des machines. Pourquoi lui donner
   `gather_subset:` plutôt que `gather_facts: false` ?

   <details><summary>Réponse</summary>

   Avec `gather_facts: false`, l'adresse n'existerait pas, sauf dans le cache.
   `gather_subset:` avec `network` collecte l'adresse sans la mémoire, les
   disques ni les montages.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Les custom facts** : une machine peut publier ses propres facts, déposés
  dans `/etc/ansible/facts.d/` et rangés sous `ansible_local`. C'est le sujet
  du lab `ecrire-code-custom-facts`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/facts-magic-vars/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie notamment les noms de modules complets
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
