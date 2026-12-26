# Lab 30 — `lineinfile:` vs `template:` (quand utiliser quoi)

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
> [README racine](../../../README.fr.md#installation) pour les détails).

## 🧠 Rappel

🔗 [**lineinfile vs template Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/lineinfile-vs-template/)

Deux modules pour **modifier des fichiers de config**, deux philosophies opposées :

- **`lineinfile:`** = chirurgie ligne par ligne. Vous ne **possédez pas** le fichier
  entier — vous ajoutez/modifiez **1 ou 2 lignes** ciblées par regex. Conserve le
  reste intact.
- **`template:`** = réécriture complète. Vous **possédez** le fichier — vous
  régénérez tout depuis un template Jinja2.

Choisir le mauvais module mène à **deux problèmes différents** :

- `lineinfile:` sur 20 lignes → 20 tâches, regex fragiles, illisible.
- `template:` sur un fichier que vous ne possédez pas → vous écrasez les
  modifications de l'utilisateur ou d'autres outils.

Les exercices portent sur l'entrée `sauvegarde.lab` de `/etc/hosts` et sur un
fichier `/etc/rapport.ini`. Le challenge reprend les mêmes gestes sur d'autres
fichiers.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Ajouter** une ligne avec `lineinfile:` sans toucher au reste du fichier.
2. **Remplacer** une ligne grâce à une `regexp:` sur ce qui ne change pas.
3. **Générer** un fichier entier avec `template:` depuis des variables.
4. **Constater** qu'un `template:` efface ce qu'un autre outil a ajouté.
5. **Choisir** entre `lineinfile:`, `blockinfile:` et `template:`.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -m ansible.builtin.command -a "cat /etc/hosts"
```

Notez les lignes déjà présentes dans `/etc/hosts` : elles doivent toutes
survivre aux exercices.

Tous les exercices vont dans `labs/ecrire-code/lineinfile-vs-template/lab.yml`,
un play sur `db1.lab` avec `become: true`.

## 📚 Exercice 1 — Ajouter une ligne avec `lineinfile:`

Écrivez une tâche `ansible.builtin.lineinfile` qui ajoute la ligne
`192.168.99.50 sauvegarde.lab` à `/etc/hosts`, avec seulement `path:` et
`line:`.

Lancez le playbook deux fois, puis relisez le fichier :

```bash
ansible-playbook labs/ecrire-code/lineinfile-vs-template/lab.yml
ansible-playbook labs/ecrire-code/lineinfile-vs-template/lab.yml
ansible db1.lab -m ansible.builtin.command -a "grep -n sauvegarde /etc/hosts"
```

La tâche est `changed` puis `ok`, et la ligne n'apparaît qu'une fois. Sans
`regexp:`, `lineinfile` cherche la ligne **exacte** : si elle existe, il ne
fait rien. Les autres lignes du fichier n'ont pas bougé.

## 📚 Exercice 2 — Changer la ligne : le piège sans `regexp:`

Le serveur de sauvegarde change d'adresse. Dans votre tâche, remplacez
`192.168.99.50` par `192.168.99.51`, toujours sans `regexp:`, et relancez.

```bash
ansible db1.lab -m ansible.builtin.command -a "grep -n sauvegarde /etc/hosts"
```

```text
18:192.168.99.50 sauvegarde.lab
19:192.168.99.51 sauvegarde.lab
```

La nouvelle ligne n'existait pas à l'identique : `lineinfile` l'a **ajoutée**,
et l'ancienne est restée. Le même nom pointe maintenant vers deux adresses.
C'est ainsi qu'un fichier se remplit de doublons : pas en rejouant la même
ligne, mais en la changeant sans dire laquelle remplacer.

Ajoutez une `regexp:` qui reconnaît la partie qui ne change pas, le nom :
`'\ssauvegarde\.lab$'`. Passez l'adresse à `192.168.99.52` et relancez.

```text
18:192.168.99.50 sauvegarde.lab
19:192.168.99.52 sauvegarde.lab
```

La regexp a remplacé une ligne, la **dernière** qu'elle reconnaît. Le doublon
de la ligne 18 est toujours là. Pour repartir propre, ajoutez avant votre tâche
une tâche avec la même `regexp:` et `state: absent` : elle retire **toutes**
les lignes reconnues. Relancez deux fois : il ne reste qu'une ligne, et le
second passage est `ok`.

Retirez ensuite cette tâche `state: absent`, sinon votre playbook supprime et
réécrit la ligne à chaque passage.

## 📚 Exercice 3 — Générer un fichier entier avec `template:`

`/etc/rapport.ini` appartient à votre application : personne d'autre ne
l'écrit. Il se génère en entier. Ajoutez au play ces variables :

```yaml
  vars:
    rapport:
      dossier: /var/lib/rapport
      frequence: quotidienne
```

Créez `labs/ecrire-code/lineinfile-vs-template/templates/rapport.ini.j2`, qui
doit produire :

```ini
[rapport]
dossier = /var/lib/rapport
frequence = quotidienne

[envoi]
destinataire = ops@example.org
```

Les deux premières valeurs viennent des variables, avec `{{ rapport.dossier }}`
et `{{ rapport.frequence }}`. Ajoutez une tâche `ansible.builtin.template` avec
`src: rapport.ini.j2`, `dest: /etc/rapport.ini` et `mode: "0644"`. Le module
cherche `src` dans le dossier `templates/` voisin du playbook.

Lancez deux fois : `changed` puis `ok`.

## 📚 Exercice 4 — Ce que `template:` fait d'une ligne ajoutée

Un collègue ajoute un délai au fichier, avec `lineinfile` :

```bash
ansible db1.lab -b -m ansible.builtin.lineinfile -a "path=/etc/rapport.ini regexp='^delai\s*=' line='delai = 30'"
ansible db1.lab -m ansible.builtin.command -a "cat -n /etc/rapport.ini"
```

La clé était absente : `lineinfile` l'a ajoutée **en fin de fichier**, donc
dans la section `[envoi]`, quelle que soit la section voulue. Le module ne
connaît pas la structure INI.

Relancez maintenant votre playbook, puis relisez le fichier. La tâche
`template` est `changed`, et la ligne `delai = 30` a **disparu** : le template
réécrit tout le fichier à chaque écart. C'est voulu pour un fichier qui vous
appartient. C'est un incident pour un fichier partagé : sur `/etc/hosts`, un
template effacerait les lignes posées par d'autres.

Pour garder ce délai, ajoutez-le au template, jamais à la main.

## 📚 Exercice 5 — Choisir le module

| Cas | Module |
|---|---|
| Une ligne dans un fichier que d'autres écrivent aussi (`/etc/hosts`) | `lineinfile:` |
| Quelques lignes liées dans un fichier partagé | `blockinfile:` |
| Un fichier qui vous appartient en entier (`/etc/rapport.ini`) | `template:` |

Pour chacun de ces fichiers de `db1.lab`, écrivez dans un commentaire de
`lab.yml` le module que vous choisiriez et pourquoi :

- `/etc/sudoers.d/rapport`, un fichier que vous créez pour votre application ;
- `/etc/hosts`, où vous devez déclarer trois serveurs ;
- `/etc/ssh/sshd_config`, où vous changez une seule directive.

## 🔍 Observations à noter

- **Sans `regexp:`**, rejouer la même ligne ne l'ajoute pas une deuxième fois ;
  la changer l'ajoute à côté de l'ancienne.
- **La `regexp:`** reconnaît ce qui ne change pas (une clé, un nom), pas la
  ligne entière.
- **Une seule ligne remplacée** : la dernière reconnue. `state: absent`
  retire toutes les lignes reconnues.
- **`template:`** réécrit le fichier entier : tout ajout fait par ailleurs
  disparaît au passage suivant.

## 🤔 Questions de réflexion

1. Vous ajoutez une règle à `/etc/sudoers` avec `lineinfile:`. Pourquoi
   `validate: 'visudo -cf %s'` est-il indispensable ?
2. Vous générez `/etc/hosts` avec `template:` à partir de `groups['all']`.
   Que deviennent les entrées posées par un autre outil ?
3. Vous avez cinq réglages à poser dans `/etc/sysctl.conf`. Comparez cinq
   `lineinfile:`, un `blockinfile:` et un `template:` qui génère
   `/etc/sysctl.d/99-rapport.conf`.

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation
pytest+testinfra.

## 💡 Pour aller plus loin

- **`insertafter:`** / **`insertbefore:`** placent une ligne ajoutée après ou
  avant une ligne repère, par exemple sous `[envoi]`.
- **`ansible.builtin.replace`** remplace **toutes** les occurrences d'un motif
  dans un fichier, là où `lineinfile` traite une ligne.
- **Fichier drop-in** : plutôt que de modifier le fichier global d'un service,
  déposez votre propre fichier dans son dossier `.d/` avec `template:`. Vous
  possédez ce fichier entier sans toucher aux autres.

## 🧹 Nettoyage

```bash
rm -f labs/ecrire-code/lineinfile-vs-template/lab.yml
rm -f labs/ecrire-code/lineinfile-vs-template/templates/rapport.ini.j2
dsoxlab clean ecrire-code-lineinfile-vs-template
```

`dsoxlab clean` retire les lignes `sauvegarde.lab` de `/etc/hosts` et le
fichier `/etc/rapport.ini`, ainsi que ce que le challenge a posé.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/lineinfile-vs-template/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/lineinfile-vs-template/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/lineinfile-vs-template/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
