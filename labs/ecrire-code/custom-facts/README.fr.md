# Custom facts : facts.d et ansible_local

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

🔗 [**Custom facts Ansible : facts.d/*.fact, INI vs script Bash, ansible_local**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/custom-facts/)

Un custom fact est un fichier `.fact` que vous déposez sur la machine, dans
`/etc/ansible/facts.d/`. À chaque collecte, Ansible le relit et range son
contenu sous `ansible_local`. Le mode du fichier décide de ce qu'il en fait :
en `0644`, il **lit** le fichier, qui doit être en INI ou en JSON ; en `0755`,
il **l'exécute** et lit ce que le script affiche.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Déposer** un custom fact INI et le relire avec `filter=ansible_local`.
2. **Relire** un fact dans le play qui vient de le déposer.
3. **Écrire** un script de fact qui affiche du JSON, et lui donner le bon
   mode.
4. **Lire** un fact dont le nom contient un tiret.
5. **Reconnaître** un fichier qu'Ansible ne sait pas lire.
6. **Ne collecter que** les custom facts avec `gather_subset:`.

## 🔧 Préparation

Les exercices déposent des fichiers dans `/etc/ansible/facts.d/` sur
**db1.lab**. Placez-vous à la racine du dépôt, vérifiez que la machine
répond, puis créez le dossier de travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/custom-facts/essai
```

Le `ansible.cfg` du dépôt garde les facts **en cache pendant 2 heures**. Tant
que le cache est valable, Ansible ne recollecte pas et la tâche
`Gathering Facts` n'apparaît pas. L'option `--flush-cache` vide le cache au
lancement.

## 📚 Exercice 1 : un custom fact INI

Créez `labs/ecrire-code/custom-facts/essai/deposer-ini.yml` :

```yaml
---
- name: Déposer un custom fact INI
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer /etc/ansible/facts.d
      ansible.builtin.file:
        path: /etc/ansible/facts.d
        state: directory
        mode: "0755"

    - name: Déposer server.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/server.fact
        mode: "0644"
        content: |
          [meta]
          role = database
          environment = production

          [deployment]
          version = 1.4.2
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/deposer-ini.yml
```

Affichez maintenant les seuls custom facts de db1, avec le module `setup` et
son filtre. Écrivez la commande vous-même.

<details><summary>Réponse</summary>

```bash
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
db1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_local": {
            "server": {
                "deployment": {
                    "version": "1.4.2"
                },
                "meta": {
                    "environment": "production",
                    "role": "database"
                }
            }
        }
    },
    "changed": false
}
```

Le nom du fichier sans `.fact` devient la clé `server`, et chaque section INI
devient une clé en dessous. Le chemin complet se lit
`ansible_local.server.meta.role`. Les valeurs d'un fichier INI sont toujours
des chaînes : `"1.4.2"`.

</details>

## 📚 Exercice 2 : relire dans le même play

Créez `labs/ecrire-code/custom-facts/essai/meme-play.yml`. Le play affiche la
même valeur trois fois : avant le dépôt, juste après, puis après une tâche
`setup` :

```yaml
---
- name: Déposer un fact puis le lire dans le même play
  hosts: db1.lab
  become: true
  tasks:
    - name: Valeur avant le dépôt
      ansible.builtin.debug:
        msg: "avant : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"

    - name: Déposer couleur.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/couleur.fact
        mode: "0644"
        content: |
          [meta]
          teinte = bleu

    - name: Valeur après le dépôt
      ansible.builtin.debug:
        msg: "après dépôt : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"

    - name: Relire les facts
      ansible.builtin.setup:

    - name: Valeur après setup
      ansible.builtin.debug:
        msg: "après setup : {{ ansible_local.couleur.meta.teinte | default('ABSENT') }}"
```

Le filtre `default('ABSENT')` affiche ce texte quand la valeur manque, au lieu
de faire échouer la tâche. **Avant de lancer**, prédisez les trois valeurs :

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/meme-play.yml --flush-cache
```

<details><summary>Réponse</summary>

```text
TASK [Valeur avant le dépôt] ***************************************************
ok: [db1.lab] => {
    "msg": "avant : ABSENT"
}

TASK [Déposer couleur.fact] ****************************************************
changed: [db1.lab]

TASK [Valeur après le dépôt] ***************************************************
ok: [db1.lab] => {
    "msg": "après dépôt : ABSENT"
}

TASK [Relire les facts] ********************************************************
ok: [db1.lab]

TASK [Valeur après setup] ******************************************************
ok: [db1.lab] => {
    "msg": "après setup : bleu"
}
```

La collecte du début de play a eu lieu avant le dépôt. Déposer le fichier ne
change pas les facts déjà en mémoire : il faut une nouvelle collecte, ici la
tâche `ansible.builtin.setup` sans argument.

</details>

Relancez **sans** `--flush-cache`. **Avant de lancer**, prédisez les trois
valeurs.

<details><summary>Réponse</summary>

```text
ok: [db1.lab] => {
    "msg": "avant : bleu"
}
...
ok: [db1.lab] => {
    "msg": "après dépôt : bleu"
}
...
ok: [db1.lab] => {
    "msg": "après setup : bleu"
}
```

Les trois valeurs sont `bleu` : le fichier est déjà sur db1, et le cache a
gardé les facts relus par `setup` au lancement précédent. Un playbook qui
oublie la tâche `setup` peut donc marcher au deuxième lancement et échouer sur
une machine neuve. Testez avec `--flush-cache`.

</details>

## 📚 Exercice 3 : un script de fact

Un custom fact peut être un script. Ansible l'exécute et lit ce qu'il affiche,
du JSON le plus souvent. Créez
`labs/ecrire-code/custom-facts/essai/deposer-script.yml` :

```yaml
---
- name: Déposer un custom fact dynamique
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer machine.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/machine.fact
        mode: "0755"
        content: |
          #!/bin/bash
          ???
```

Remplacez `???` par un script qui affiche un objet JSON à deux clés :
`nom`, le nom court de la machine (`hostname -s`), et `processeurs`, le nombre
de processeurs (`nproc`), **sous forme de nombre**. Un heredoc fait l'affaire :
`cat <<FIN` affiche tout le texte jusqu'à la ligne `FIN`, en remplaçant chaque
`$(commande)` par sa sortie.

Lancez le playbook, puis affichez les custom facts de db1.

<details><summary>Réponse</summary>

```yaml
        content: |
          #!/bin/bash
          cat <<FIN
          {
            "nom": "$(hostname -s)",
            "processeurs": $(nproc)
          }
          FIN
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/deposer-script.yml
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
        "ansible_local": {
            "couleur": {
                "meta": {
                    "teinte": "bleu"
                }
            },
            "machine": {
                "nom": "db1",
                "processeurs": 1
            },
            "server": {
                ...
            }
        }
```

`"db1"` est entre guillemets dans le JSON : c'est une chaîne. `$(nproc)` est
laissé sans guillemets : `processeurs` est un nombre.

</details>

Passez maintenant `mode: "0755"` à `mode: "0644"` dans le playbook, relancez,
puis affichez de nouveau les custom facts. **Avant de lancer**, prédisez ce
que devient `machine`.

<details><summary>Réponse</summary>

```text
[WARNING]: error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/machine.fact
db1.lab | SUCCESS => {
    "ansible_facts": {
        "ansible_local": {
            ...
            "machine": "error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/machine.fact",
            ...
```

En `0644`, Ansible ne lance plus le script : il essaie de lire son texte comme
de l'INI ou du JSON, et n'y arrive pas. La collecte réussit quand même, et la
valeur de `machine` devient ce message d'erreur. C'est la tâche qui lira
`ansible_local.machine.nom` qui échouera. Un fichier INI, lui, reste en
`0644` : en `0755`, Ansible essaierait de l'exécuter.

</details>

Remettez `mode: "0755"` et relancez le playbook avant de continuer.

## 📚 Exercice 4 : un tiret dans le nom

Créez `labs/ecrire-code/custom-facts/essai/tiret.yml` :

```yaml
---
- name: Lire un fact dont le nom porte un tiret
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer mon-app.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/mon-app.fact
        mode: "0644"
        content: |
          [release]
          tag = v3.1

    - name: Relire les facts
      ansible.builtin.setup:

    - name: Afficher le tag
      ansible.builtin.debug:
        msg: "tag : {{ ansible_local.mon-app.release.tag }}"
```

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/tiret.yml
```

<details><summary>Réponse</summary>

```text
TASK [Afficher le tag] *********************************************************
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'mon'
```

Dans `ansible_local.mon-app`, le tiret est lu comme une soustraction :
Ansible cherche une clé `mon`, puis voudrait lui retirer `app`.

</details>

Corrigez l'expression pour lire la clé `mon-app` entre crochets, puis
relancez.

<details><summary>Réponse</summary>

```yaml
        msg: "tag : {{ ansible_local['mon-app'].release.tag }}"
```

```text
TASK [Afficher le tag] *********************************************************
ok: [db1.lab] => {
    "msg": "tag : v3.1"
}
```

Entre crochets et guillemets, le nom est une chaîne, tiret compris. La suite
du chemin reprend la notation pointée.

</details>

## 📚 Exercice 5 : un fichier qu'Ansible ne sait pas lire

Créez `labs/ecrire-code/custom-facts/essai/yaml.yml`, qui dépose un fichier
écrit en YAML :

```yaml
---
- name: Déposer un fact au format YAML
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Déposer reseau.fact
      ansible.builtin.copy:
        dest: /etc/ansible/facts.d/reseau.fact
        mode: "0644"
        content: |
          vlan: 120
          passerelle: 10.10.20.1
```

Lancez-le, puis affichez les custom facts. **Avant de lancer**, prédisez la
valeur de `reseau`.

<details><summary>Réponse</summary>

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/yaml.yml
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
```

```text
[WARNING]: error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/reseau.fact
...
            "reseau": "error loading facts as JSON or ini - please check content: /etc/ansible/facts.d/reseau.fact",
```

Un fichier statique doit être en INI ou en JSON : le YAML n'est pas reconnu.
Le symptôme est le même que pour un script en `0644`. Devant ce message,
vérifiez le mode du fichier, puis son format.

</details>

Retirez ce fichier avant de continuer :

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/ansible/facts.d/reseau.fact state=absent"
```

## 📚 Exercice 6 : ne collecter que les custom facts

Créez `labs/ecrire-code/custom-facts/essai/local-seul.yml` :

```yaml
---
- name: Ne collecter que les custom facts
  hosts: db1.lab
  gather_subset:
    - "!all"
    - "!min"
    - local
  tasks:
    - name: Ce qui a été collecté
      ansible.builtin.debug:
        msg:
          - "custom facts : {{ ansible_local | list }}"
          - "systeme : {{ ansible_facts['distribution'] | default('non collecté') }}"
```

Le filtre `list` donne les noms des clés de `ansible_local`. **Avant de
lancer**, prédisez les deux lignes.

```bash
ansible-playbook labs/ecrire-code/custom-facts/essai/local-seul.yml --flush-cache
```

<details><summary>Réponse</summary>

```text
ok: [db1.lab] => {
    "msg": [
        "custom facts : ['couleur', 'machine', 'mon-app', 'server']",
        "systeme : non collecté"
    ]
}
```

Le sous-ensemble `local` ne ramène que les custom facts. `!min` écarte le
socle, dont la distribution.

</details>

## 🧹 Nettoyage

Retirez les custom facts déposés par le cours, puis le dossier de travail :

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/ansible/facts.d state=absent"
rm -r labs/ecrire-code/custom-facts/essai
```

## 🔍 Observations à noter

- Un custom fact vit sur la machine, dans `/etc/ansible/facts.d/<nom>.fact`,
  et se lit `ansible_local.<nom>.<section>.<clé>`.
- En `0644`, Ansible lit le fichier (INI ou JSON). En `0755`, il l'exécute et
  lit ce que le script affiche.
- Un fichier mal lu ne fait pas échouer la collecte : sa valeur devient le
  message `error loading facts as JSON or ini`.
- Un fact déposé pendant le play n'est visible qu'après une nouvelle tâche
  `ansible.builtin.setup`. Le cache peut cacher cet oubli.
- Un nom avec un tiret se lit entre crochets : `ansible_local['mon-app']`.

## 🤔 Questions de réflexion

1. Où ranger la version de l'application installée sur une machine : dans un
   custom fact, dans `host_vars/`, ou avec `set_fact` ?

   <details><summary>Réponse</summary>

   Dans un custom fact, si c'est la machine qui sait quelle version elle
   porte : la valeur reste sur la machine d'une exécution à l'autre.
   `host_vars/` convient à une valeur que vous décidez à l'avance et
   versionnez dans le dépôt. `set_fact` ne dure que le temps de l'exécution
   en cours.

   </details>

2. Un script de fact est déposé dans un dossier où un utilisateur ordinaire
   peut écrire. Quel est le risque ?

   <details><summary>Réponse</summary>

   La collecte des facts se fait souvent avec `become: true`. Cet utilisateur
   pourrait remplacer le script, qu'Ansible exécuterait alors en root. Le
   dossier et les scripts doivent appartenir à root.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Un autre dossier** : le module `setup` accepte `fact_path:` pour lire les
  custom facts ailleurs que dans `/etc/ansible/facts.d/`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/custom-facts/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie notamment les noms de modules complets
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
