# register et set_fact : capturer et créer des variables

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

🔗 [**register et set_fact Ansible : capture, durée de vie, cacheable**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/register-set-fact/)

`register:` range le résultat d'une tâche dans une variable : code retour,
sortie, état `changed`, et les champs propres au module. `set_fact:` crée une
variable pendant l'exécution, souvent à partir de ces résultats. Les deux sont
attachées à la **machine** et restent disponibles jusqu'à la fin de
l'exécution, y compris dans les plays suivants.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Capturer** le résultat d'une commande et lire ses champs.
2. **Empêcher** une commande en lecture seule de se déclarer `changed`.
3. **Lire** ce que `register:` capture dans une boucle.
4. **Assembler** deux résultats avec `set_fact:`.
5. **Dire** jusqu'où une variable enregistrée reste visible.
6. **Situer** `set_fact:` dans l'ordre de précédence.
7. **Garder** un fact d'une exécution à l'autre avec `cacheable: true`.

## 🔧 Préparation

Placez-vous à la racine du dépôt, vérifiez que db1 répond, puis créez le
dossier de travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/register-set-fact/essai
```

Les playbooks de ce cours portent `gather_facts: false` : aucun n'a besoin des
facts, toutes les valeurs viennent des commandes qu'ils lancent.

## 📚 Exercice 1 : capturer une commande

Créez `labs/ecrire-code/register-set-fact/essai/register.yml` :

```yaml
---
- name: Capturer le résultat d'une commande
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire la version d'OpenSSL
      ansible.builtin.command: openssl version
      register: ssl_result

    - name: Afficher toute la variable
      ansible.builtin.debug:
        var: ssl_result

    - name: Afficher seulement la sortie
      ansible.builtin.debug:
        msg: "openssl : {{ ssl_result.??? }}"
```

Remplacez `???` par le champ qui porte ce que la commande a affiché. Lancez le
playbook une première fois pour voir toute la variable :

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/register.yml
```

<details><summary>Réponse</summary>

```text
ok: [db1.lab] => {
    "ssl_result": {
        "changed": true,
        "cmd": [
            "openssl",
            "version"
        ],
        "delta": "0:00:00.011529",
        "end": "...",
        "failed": false,
        "msg": "",
        "rc": 0,
        "start": "...",
        "stderr": "",
        "stderr_lines": [],
        "stdout": "OpenSSL 3.5.9 ...",
        "stdout_lines": [
            "OpenSSL 3.5.9 ..."
        ]
    }
}
```

Le champ est `stdout`, la sortie en une chaîne. `stdout_lines` donne la même
sortie découpée en lignes, `rc` le code retour, `stderr` les erreurs.

```yaml
        msg: "openssl : {{ ssl_result.stdout }}"
```

</details>

Regardez le `PLAY RECAP`, puis relancez le playbook. **Avant de relancer**,
prédisez la valeur de `changed`.

<details><summary>Réponse</summary>

```text
db1.lab                    : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`changed=1` à chaque passage. Le module `command` ne sait pas ce que fait la
commande : il annonce toujours un changement. Pour une commande qui ne fait
que lire, c'est faux, et le playbook n'est plus idempotent.

</details>

Ajoutez `changed_when: false` sous `register: ssl_result`, puis relancez.

<details><summary>Réponse</summary>

```text
db1.lab                    : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

La variable porte maintenant `"changed": false` et un champ de plus,
`"changed_when_result": false`.

</details>

## 📚 Exercice 2 : agir selon un résultat

Créez `labs/ecrire-code/register-set-fact/essai/stat.yml`. Le module `stat`
regarde un fichier sans le modifier. La dernière tâche porte `when:`, que le
module suivant détaille : la tâche ne s'exécute que si la condition est vraie.

```yaml
---
- name: Agir selon l'état d'un fichier
  hosts: db1.lab
  become: true
  gather_facts: false
  vars:
    chemin: /etc/passwd
  tasks:
    - name: Regarder le fichier
      ansible.builtin.stat:
        path: "{{ chemin }}"
      register: fichier

    - name: Afficher ce que stat a vu
      ansible.builtin.debug:
        msg: "{{ chemin }} existe : {{ fichier.stat.exists }}"

    - name: Écrire un compte rendu si le fichier existe
      ansible.builtin.copy:
        content: "{{ chemin }} fait {{ fichier.stat.size }} octets\n"
        dest: /tmp/register-stat.txt
        mode: "0644"
      when: fichier.stat.exists
```

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/stat.yml
```

Les champs de `stat` sont rangés sous `.stat` : `exists`, `size`, `mode`,
`isdir`… Relancez sur un fichier qui n'existe pas. **Avant de lancer**,
prédisez ce que font les deux dernières tâches.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/stat.yml -e chemin=/etc/absent
```

<details><summary>Réponse</summary>

```text
TASK [Afficher ce que stat a vu] ***********************************************
ok: [db1.lab] => {
    "msg": "/etc/absent existe : False"
}

TASK [Écrire un compte rendu si le fichier existe] *****************************
skipping: [db1.lab]
```

`stat` réussit même si le fichier n'existe pas : il le dit dans `exists`. La
condition est fausse, la tâche est sautée. Elle ne lit donc jamais
`fichier.stat.size`, qui n'existe pas pour un fichier absent.

</details>

## 📚 Exercice 3 : capturer dans une boucle

Créez `labs/ecrire-code/register-set-fact/essai/boucle.yml`. La première tâche
porte `loop:`, que le module suivant détaille : elle s'exécute une fois par
élément de la liste, avec l'élément dans `item`.

```yaml
---
- name: Capturer dans une boucle
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire l'état de trois services
      ansible.builtin.command: "systemctl is-active {{ item }}"
      loop:
        - sshd
        - chronyd
        - httpd
      register: services
      changed_when: false
      failed_when: false

    - name: Lire la sortie comme sans boucle
      ansible.builtin.debug:
        msg: "{{ services.stdout }}"
```

`failed_when: false` garde la tâche en succès quand un service est arrêté :
`systemctl is-active` sort alors avec un code non nul.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/boucle.yml
```

<details><summary>Réponse</summary>

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.debug' failed: Error while resolving value for 'msg': object of type 'dict' has no attribute 'stdout'
```

Avec une boucle, `register:` ne range pas un résultat mais une liste de
résultats, sous `results`. Il n'y a pas de `stdout` au premier niveau.

</details>

Corrigez la dernière tâche pour afficher la liste des trois sorties. Le filtre
`map(attribute='stdout')` prend le champ `stdout` de chaque élément, et
`list` en fait une liste. Ajoutez ensuite une tâche qui affiche le nom et le
code retour du troisième passage : `results[2]`, avec ses champs `item` et
`rc`.

<details><summary>Réponse</summary>

```yaml
    - name: Lire les trois sorties
      ansible.builtin.debug:
        msg: "{{ services.results | map(attribute='stdout') | list }}"

    - name: Lire le troisième passage
      ansible.builtin.debug:
        msg: "{{ services.results[2].item }} : rc={{ services.results[2].rc }}"
```

```text
ok: [db1.lab] => {
    "msg": [
        "active",
        "active",
        "inactive"
    ]
}
...
ok: [db1.lab] => {
    "msg": "httpd : rc=3"
}
```

httpd n'est pas installé sur db1 : `systemctl` le dit `inactive` et sort en 3.

</details>

## 📚 Exercice 4 : assembler deux résultats

Créez `labs/ecrire-code/register-set-fact/essai/set-fact.yml` :

```yaml
---
- name: Assembler deux résultats
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire le compte de connexion
      ansible.builtin.command: id -un
      register: compte
      changed_when: false

    - name: Lire le nombre de processeurs
      ansible.builtin.command: nproc
      register: cpu
      changed_when: false

    - name: Assembler les deux valeurs
      ansible.builtin.set_fact:
        resume: ???

    - name: Afficher le fact
      ansible.builtin.debug:
        var: resume
```

Remplacez `???` pour que `resume` vaille le compte, une barre oblique, puis le
nombre de processeurs, par exemple `deploy/4`.

<details><summary>Réponse</summary>

```yaml
        resume: "{{ compte.stdout }}/{{ cpu.stdout }}"
```

```text
ok: [db1.lab] => {
    "resume": "root/1"
}
```

Le compte est `root` : le `ansible.cfg` du dépôt active `become`, donc les
commandes tournent en root. Les guillemets sont obligatoires : une valeur YAML qui commence par `{{` doit
être une chaîne. `resume` est disponible dès la tâche suivante.

</details>

## 📚 Exercice 5 : jusqu'où une variable reste visible

Créez `labs/ecrire-code/register-set-fact/essai/portee.yml`, avec trois plays :

```yaml
---
- name: Premier play, sur db1
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire le noyau
      ansible.builtin.command: uname -r
      register: noyau
      changed_when: false

    - name: Créer un fact
      ansible.builtin.set_fact:
        role_machine: base de données

- name: Second play, toujours sur db1
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Relire les deux variables
      ansible.builtin.debug:
        msg: "{{ role_machine | default('ABSENT') }} / {{ noyau.stdout | default('ABSENT') }}"

- name: Troisième play, sur web1
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Lire le fact sur web1
      ansible.builtin.debug:
        msg: "ici : {{ role_machine | default('ABSENT') }}"

    - name: Lire le fact de db1
      ansible.builtin.debug:
        msg: "chez db1 : {{ hostvars['db1.lab']['role_machine'] }}"
```

Le filtre `default('ABSENT')` affiche ce texte quand la variable n'existe pas.
**Avant de lancer**, prédisez les trois messages.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/portee.yml
```

<details><summary>Réponse</summary>

```text
TASK [Relire les deux variables] ***********************************************
ok: [db1.lab] => {
    "msg": "base de données / 5.14.0-...el9_....x86_64"
}
...
TASK [Lire le fact sur web1] ***************************************************
ok: [web1.lab] => {
    "msg": "ici : ABSENT"
}

TASK [Lire le fact de db1] *****************************************************
ok: [web1.lab] => {
    "msg": "chez db1 : base de données"
}
```

Une variable enregistrée et un `set_fact` ne s'arrêtent pas à la fin du play :
ils restent attachés à db1 pour toute l'exécution. Une autre machine ne les a
pas, mais peut les lire chez db1 par `hostvars`. À la fin de
`ansible-playbook`, les deux disparaissent.

</details>

## 📚 Exercice 6 : qui gagne

Créez `labs/ecrire-code/register-set-fact/essai/precedence.yml` :

```yaml
---
- name: Qui gagne
  hosts: db1.lab
  gather_facts: false
  vars:
    couleur: bleu
  tasks:
    - name: Valeur de départ
      ansible.builtin.debug:
        msg: "avant : {{ couleur }}"

    - name: Recalculer la couleur
      ansible.builtin.set_fact:
        couleur: vert

    - name: Valeur après set_fact
      ansible.builtin.debug:
        msg: "après set_fact : {{ couleur }}"
```

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/precedence.yml
```

La sortie donne `avant : bleu`, puis `après set_fact : vert`. Dans l'ordre de
précédence de la documentation Ansible, les `vars:` du play sont au niveau 12,
`vars_files:` au 14, `set_fact` et les variables enregistrées au 19, les
extra vars (`-e`) au 22. Relancez avec une extra var. **Avant de lancer**,
prédisez les deux messages.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/precedence.yml -e couleur=rouge
```

<details><summary>Réponse</summary>

```text
ok: [db1.lab] => {
    "msg": "avant : rouge"
}
...
ok: [db1.lab] => {
    "msg": "après set_fact : rouge"
}
```

`-e` gagne toujours, même sur un `set_fact` posé ensuite. La tâche
`set_fact` réussit, mais sa valeur ne se voit pas.

</details>

## 📚 Exercice 7 : garder un fact d'une exécution à l'autre

Le `ansible.cfg` du dépôt garde les facts **en cache pendant 2 heures**, dans
`.ansible_facts/`. `cacheable: true` range un `set_fact` dans ce cache. Créez
`labs/ecrire-code/register-set-fact/essai/cache.yml` :

```yaml
---
- name: Garder un fact d'une exécution à l'autre
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Lire la date du jour
      ansible.builtin.command: date +%F
      register: jour
      changed_when: false

    - name: Fact gardé dans le cache
      ansible.builtin.set_fact:
        dernier_passage: "{{ jour.stdout }}"
        cacheable: true

    - name: Fact oublié à la fin
      ansible.builtin.set_fact:
        passage_ephemere: "{{ jour.stdout }}"
```

Puis `labs/ecrire-code/register-set-fact/essai/lire-cache.yml`, qui ne fait
que relire :

```yaml
---
- name: Relire dans une autre exécution
  hosts: db1.lab
  gather_facts: false
  tasks:
    - name: Afficher les deux facts
      ansible.builtin.debug:
        msg:
          - "dernier_passage : {{ ansible_facts['dernier_passage'] | default('ABSENT') }}"
          - "passage_ephemere : {{ passage_ephemere | default('ABSENT') }}"
```

Un fact relu depuis le cache se range sous `ansible_facts`. Le lire par son
seul nom, `dernier_passage`, marche encore, mais affiche un avertissement
`INJECT_FACTS_AS_VARS` : cette écriture disparaît en ansible-core 2.24.

Lancez le premier en vidant le cache, puis le second. **Avant de lancer**,
prédisez les deux lignes.

```bash
ansible-playbook labs/ecrire-code/register-set-fact/essai/cache.yml --flush-cache
ansible-playbook labs/ecrire-code/register-set-fact/essai/lire-cache.yml
```

<details><summary>Réponse</summary>

```text
ok: [db1.lab] => {
    "msg": [
        "dernier_passage : <date du jour, AAAA-MM-JJ>",
        "passage_ephemere : ABSENT"
    ]
}
```

Seul le fact `cacheable` a survécu à la fin de la première exécution.

</details>

Le cache se lit aussi sans playbook, par un ad-hoc sur `localhost` :

```bash
ansible localhost -m ansible.builtin.debug -a "msg={{ hostvars['db1.lab']['ansible_facts']['dernier_passage'] | default('ABSENT') }}"
```

N'ouvrez pas les fichiers de `.ansible_facts/` : leur format est interne à
ansible-core. Depuis la 2.21, tout le contenu est une seule chaîne JSON
échappée, sous une clé `__payload__`, illisible à l'œil.

Relancez enfin `lire-cache.yml` avec `--flush-cache`. **Avant de lancer**,
prédisez la valeur de `dernier_passage`.

<details><summary>Réponse</summary>

```text
        "dernier_passage : ABSENT",
        "passage_ephemere : ABSENT"
```

`--flush-cache` vide le cache au lancement : le fact est perdu. Sans cache
configuré, `cacheable: true` ne garde rien d'une exécution à l'autre.

</details>

## 🧹 Nettoyage

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/register-stat.txt state=absent"
rm -r labs/ecrire-code/register-set-fact/essai
```

## 🔍 Observations à noter

- `register:` capture `rc`, `stdout`, `stdout_lines`, `stderr`, `changed`,
  `failed`, et les champs propres au module (`stat.exists` pour `stat`).
- Une commande en lecture seule porte `changed_when: false`, sinon elle
  annonce un changement à chaque passage.
- Dans une boucle, le résultat est une liste sous `results`.
- `register:` et `set_fact:` restent attachés à la machine jusqu'à la fin de
  l'exécution, d'un play à l'autre. Une autre machine les lit par `hostvars`.
- `set_fact` est au niveau 19 de la précédence : il bat les `vars:` du play,
  mais jamais `-e`.
- `cacheable: true` ne garde un fact d'une exécution à l'autre que si un cache
  de facts persistant est configuré.

## 🤔 Questions de réflexion

1. Une boucle installe cinq paquets avec `register: paquets`. Comment
   n'afficher que ceux qui ont changé ?

   <details><summary>Réponse</summary>

   Avec `paquets.results | selectattr('changed') | map(attribute='item') | list` :
   `selectattr('changed')` garde les passages dont `changed` est vrai.

   </details>

2. Un `set_fact` ne change pas une valeur que vous voyez passer en `-e` dans
   la CI. Pourquoi ?

   <details><summary>Réponse</summary>

   Les extra vars sont au niveau 22, au-dessus de `set_fact` (19). Elles
   gagnent toujours : la tâche réussit, mais sa valeur reste cachée.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`from_json`** : une commande qui affiche du JSON se lit avec
  `resultat.stdout | from_json`, qui rend une structure manipulable.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/register-set-fact/challenge/solution.yml
```

Le fichier `.ansible-lint` à la racine du dépôt impose le profil
`production`. Le linter vérifie entre autres les noms complets des modules
(FQCN), un `name:` sur chaque tâche et les modes de fichier écrits en chaîne.
