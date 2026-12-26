# Un identifiant que personne ne devrait avoir à taper

## La situation

L'outil de support corrèle les incidents par un identifiant système : nom
court de l'hôte, puis noyau en cours d'exécution. Aujourd'hui, quelqu'un
compose cette chaîne à la main et la colle dans le ticket, en se trompant à
peu près une fois sur cinq, en général juste après une mise à jour de noyau,
quand la machine ne fait plus tourner ce que le ticket prétend. L'hôte connaît
parfaitement les deux moitiés. Il suffit de les lui demander, d'assembler la
réponse, et de l'écrire. Vous le faites sur **db1.lab**, sans collecter ses
facts.

Votre mission :

1. Capturer le **nom court de l'hôte** et la **version du noyau** avec deux
   commandes en lecture seule, en conservant chaque résultat.
2. Garantir que ces lectures ne se déclarent jamais `changed` : une commande
   qui se contente de regarder le système ne change rien et doit le dire, sinon
   votre playbook n'est plus jamais idempotent.
3. Assembler les deux valeurs capturées en un seul **fact de runtime**.
4. L'écrire sur db1 sous la forme `system_id=<hostname>:<kernel>`.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/register-set-fact/

## 🎯 Challenge : `register` puis `set_fact` pour calculer un identifiant

### ✅ Objectif

Écrire `challenge/solution.yml` qui, sur **db1.lab** et sans collecte de
facts :

1. Récupère 2 informations système avec `ansible.builtin.command` et
   `register`.
2. Les combine dans un **fact de runtime** avec `set_fact`.
3. Écrit le résultat dans `/tmp/system-id.txt`, sur une ligne :
   `system_id=<hostname>:<kernel>`.

### Squelette

```yaml
---
- name: Challenge - register puis set_fact
  hosts: db1.lab
  become: true
  gather_facts: false

  tasks:
    - name: Récupérer le hostname court
      ansible.builtin.command: ???      # commande qui affiche le nom court
      register: ???
      changed_when: ???                 # lecture seule, donc jamais changed

    - name: Récupérer la version du noyau
      ansible.builtin.command: ???      # commande qui affiche le noyau
      register: ???
      changed_when: ???

    - name: Construire system_id
      ansible.builtin.set_fact:
        system_id: ???

    - name: Poser /tmp/system-id.txt
      ansible.builtin.copy:
        dest: /tmp/system-id.txt
        content: "system_id={{ system_id }}\n"
        mode: "0644"
```

Le fact `system_id` contient le nom court, un deux-points, puis le noyau :
`db1:5.14.0-…el9_….x86_64`. Le préfixe `system_id=` est ajouté par la
tâche `copy`, pas par le fact.

#### Indices commandes

- Nom court : la commande `hostname -s` affiche `db1`, sans le domaine `.lab`.
- Noyau : la commande `uname -r` affiche quelque chose comme
  `5.14.0-…el9_….x86_64`.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/register-set-fact/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/system-id.txt"
```

> 💡 **Pièges** :
>
> - **Le cache de facts du dépôt** garde les facts 2 heures. Un playbook qui
>   lit `ansible_facts` sans les collecter peut marcher chez vous grâce à une
>   exécution précédente, puis échouer sur une machine neuve. Prenez vos deux
>   valeurs dans les commandes que vous enregistrez.
> - **Une commande en lecture seule** annonce `changed` à chaque passage tant
>   que vous ne lui dites pas le contraire.

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-register-set-fact
```

Les tests vérifient sur db1 :

- `/tmp/system-id.txt` existe ;
- il contient exactement `system_id=<hostname -s>:<uname -r>`, valeurs lues
  sur db1 au moment du test ;
- votre playbook réussit encore sur un db1 sans ce fichier et avec un cache de
  facts vide, et il ne collecte aucun fact de db1 ;
- un second passage ne change rien.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-register-set-fact
```

### 💡 Pour aller plus loin

- **Comparer avec les facts** : `ansible_facts['hostname']` et
  `ansible_facts['kernel']` donnent les mêmes valeurs après une collecte.
  Laquelle des deux approches coûte le moins sur 200 machines ?
- **Plusieurs hôtes** : `set_fact` est par machine. Ciblez `webservers` et
  écrivez un fichier par hôte.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/register-set-fact/challenge/solution.yml
   ```
