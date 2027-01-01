# Lab : les modules `archive` et `unarchive` (compresser et extraire)

> **Lab autonome.** Pré-requis unique : les VM du lab répondent au ping
> Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Si une VM ne répond pas, lancez `mise install && dsoxlab provision` à la
> racine du dépôt (voir le [README racine](../../../README.fr.md#installation)).

## Rappel

[**Modules archive et unarchive Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/archive-unarchive/)

`community.general.archive` crée une archive (`tar.gz`, `tar.bz2`, `tar.xz`,
`zip`) sur le managed node, à partir d'un ou plusieurs chemins de ce même
managed node. `ansible.builtin.unarchive` fait l'inverse : il extrait une
archive dans un dossier du managed node. Cette archive peut venir du control
node, d'une URL ou du managed node lui-même.

Le module `archive` vit dans la collection `community.general`, pas dans
`ansible-core`. Écrivez toujours `community.general.archive` :
`ansible.builtin.archive` tourne aussi, par une redirection d'ansible-core, mais
`ansible-lint --profile production` le refuse (règle `fqcn[canonical]`).

## Objectifs

À la fin de ce lab, vous saurez :

1. Créer une archive sur le managed node et la restaurer, en deux tâches qui
   convergent.
2. Prévoir ce que le slash final de `path:` change dans l'archive.
3. Retirer le dossier parent à l'extraction avec `--strip-components`.
4. Dire ce que `creates:` apporte à `unarchive`, et ce qu'il fait perdre.
5. Déployer une archive qui se trouve sur le control node.
6. Diagnostiquer trois erreurs courantes de `unarchive`.
7. Exclure un fichier d'une archive.

## Préparation

`dsoxlab run modules-fichiers-archive-unarchive` remet db1 dans son état de
départ. Travaillez depuis la racine du dépôt (`cd $ANSIBLE_TRAINING`) et
écrivez vos playbooks dans `labs/modules-fichiers/archive-unarchive/lab.yml`.
Chaque exercice remplace le contenu de ce fichier, et se lance avec :

```bash
ansible-playbook labs/modules-fichiers/archive-unarchive/lab.yml
```

Le cours travaille dans `/srv/atelier/` sur db1. Le challenge, lui, utilise
d'autres dossiers.

## Exercice 1 : archiver puis restaurer

Voici un playbook complet. Il écrit trois notes, les archive, puis restaure
l'archive dans un autre dossier :

```yaml
---
- name: Sauvegarder et restaurer des notes
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer les dossiers de l'atelier
      ansible.builtin.file:
        path: "{{ item }}"
        state: directory
        mode: "0755"
      loop:
        - /srv/atelier/notes
        - /srv/atelier/archives
        - /srv/atelier/restaure

    - name: Écrire trois notes
      ansible.builtin.copy:
        content: "Note {{ item }}\n"
        dest: "/srv/atelier/notes/{{ item }}.txt"
        mode: "0644"
      loop: [a, b, c]

    - name: Archiver le dossier des notes
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/notes.tar.gz
        format: gz
        mode: "0644"

    - name: Restaurer l'archive
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/restaure
        remote_src: true
```

`remote_src: true` dit à `unarchive` que l'archive est déjà sur le managed
node. `mode:` fixe les droits de l'archive : sans lui, `ansible-lint --profile
production` signale la tâche (règle `risky-file-permissions`). Le dossier de
destination est créé avant l'extraction : vous verrez à l'exercice 6 pourquoi.

Jouez le playbook, puis regardez ce que contient l'archive :

```bash
ansible db1.lab -m ansible.builtin.command -a "tar tzf /srv/atelier/archives/notes.tar.gz"
```

Avant de le jouer une seconde fois, notez ce que répondront les tâches
« Archiver » et « Restaurer ».

<details><summary>Réponse</summary>

L'archive contient les trois fichiers, sans dossier autour :

```text
a.txt
b.txt
c.txt
```

Au second passage, les deux tâches répondent `ok` et le récapitulatif affiche
`changed=0`. `archive` recrée pourtant le fichier à chaque passage : sa date de
modification change. Pour répondre, il compare les noms des fichiers et une
somme de contrôle de leurs en-têtes tar (taille, date, droits), pas leur
contenu. Un `ok` de `archive` ne prouve donc pas que rien n'a changé.
`unarchive` compare le contenu de l'archive avec les fichiers déjà
extraits, et n'extrait rien s'ils sont identiques. Aucune option n'est
nécessaire pour que cette restauration converge.

</details>

## Exercice 2 : le slash final de `path:`

Écrivez un playbook d'une seule tâche qui archive le même dossier, cette fois
**sans** slash final, dans `/srv/atelier/archives/notes-parent.tar.gz`.

Avant de lister l'archive avec `tar tzf`, notez ce que vous pensez y trouver.

<details><summary>Réponse</summary>

```yaml
    - name: Archiver le dossier, sans slash final
      community.general.archive:
        path: /srv/atelier/notes
        dest: /srv/atelier/archives/notes-parent.tar.gz
        format: gz
        mode: "0644"
```

```text
notes/a.txt
notes/b.txt
notes/c.txt
```

Sans slash final, l'archive garde le dossier `notes/`. Avec le slash final,
elle ne garde que son contenu. Un joker (`/srv/atelier/notes/*`) donne le même
résultat que le slash final. Le choix décide de l'endroit où les fichiers
atterriront à l'extraction : listez toujours l'archive avant de la déployer.

</details>

## Exercice 3 : extraire sans le dossier parent

Les archives publiées par les projets open source ont presque toujours un
dossier parent, comme `notes-parent.tar.gz`. Complétez cette tâche pour que
`a.txt` atterrisse directement dans `/srv/atelier/plat`, sans dossier `notes/` :

```yaml
---
- name: Extraire sans le dossier parent
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer le dossier plat
      ansible.builtin.file:
        path: /srv/atelier/plat
        state: directory
        mode: "0755"

    - name: Extraire en retirant le premier niveau
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes-parent.tar.gz
        dest: /srv/atelier/plat
        remote_src: true
        extra_opts:
          - ???
```

Vérifiez avec `find /srv/atelier/plat -type f`.

<details><summary>Réponse</summary>

```yaml
        extra_opts:
          - --strip-components=1
```

`extra_opts` passe des options à `tar`. `--strip-components=1` retire le premier
niveau de chaque chemin : `notes/a.txt` devient `a.txt`.

</details>

## Exercice 4 : ce que fait vraiment `creates:`

Reprenez le playbook de l'exercice 1 et faites-y deux changements :

- ajoutez `creates: /srv/atelier/restaure/a.txt` à la tâche « Restaurer
  l'archive » ;
- changez le contenu des notes en `"Note {{ item }}, version 2\n"`.

Jouez le playbook. Avant de lire le fichier restauré, notez ce qu'il contient :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /srv/atelier/notes/a.txt /srv/atelier/restaure/a.txt"
```

<details><summary>Réponse</summary>

La tâche « Restaurer » répond `skipping`, et le fichier restauré a gardé
l'ancienne version :

```text
Note a, version 2
Note a
```

`creates:` ne regarde qu'une chose : le fichier existe-t-il ? Ici, il existe
depuis l'exercice 1, donc la tâche est sautée, même si l'archive a changé.
`creates:` n'est pas nécessaire pour que `unarchive` converge, vous l'avez vu à
l'exercice 1. Il sert à éviter de relire une grosse archive à chaque passage,
quand on accepte de ne jamais la redéployer.

Retirez la ligne `creates:` et rejouez : la restauration répond `changed`, et le
fichier restauré contient `Note a, version 2`.

</details>

## Exercice 5 : une archive qui vient du control node

Sans `remote_src:`, `unarchive` cherche l'archive sur le control node, la copie
sur le managed node, puis l'extrait. Pour avoir une archive sur le control node,
le premier play la rapatrie avec `fetch`, que vous avez vu dans le lab
précédent.

Complétez la dernière tâche pour extraire `files/notes.tar.gz` dans
`/srv/atelier/copie` :

```yaml
---
- name: Rapatrier l'archive sur le control node
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Rapatrier notes.tar.gz
      ansible.builtin.fetch:
        src: /srv/atelier/archives/notes.tar.gz
        dest: "{{ playbook_dir }}/files/notes.tar.gz"
        flat: true

- name: Déployer l'archive depuis le control node
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer le dossier de copie
      ansible.builtin.file:
        path: /srv/atelier/copie
        state: directory
        mode: "0755"

    - name: Extraire l'archive du control node
      ansible.builtin.unarchive:
        src: ???
        dest: ???
```

Jouez-le deux fois, puis vérifiez avec `find /srv/atelier/copie -type f`.

<details><summary>Réponse</summary>

```yaml
        src: files/notes.tar.gz
        dest: /srv/atelier/copie
```

Un `src:` relatif est cherché dans le dossier `files/` à côté du playbook.
L'archive a été rapatriée dans
`labs/modules-fichiers/archive-unarchive/files/notes.tar.gz`. Au second
passage, les trois tâches répondent `ok`.

C'est la façon de déployer une archive rangée dans le dépôt Ansible, avec une
version maîtrisée et sans accès à Internet depuis les serveurs.

</details>

## Exercice 6 : diagnostiquer trois erreurs

Chaque tâche ci-dessous échoue. Lisez le message, puis trouvez la cause et la
correction avant d'ouvrir la réponse. Vous pouvez jouer chaque tâche pour voir
le message vous-même.

**Tâche 1**

```yaml
    - name: Restaurer dans un dossier neuf
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/neuf
        remote_src: true
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "dest '/srv/atelier/neuf' must be an existing dir"}
```

**Tâche 2**

```yaml
    - name: Restaurer l'archive de db1
      ansible.builtin.unarchive:
        src: /srv/atelier/archives/notes.tar.gz
        dest: /srv/atelier/restaure
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "Task failed: Could not find or access '/srv/atelier/archives/notes.tar.gz' on the Ansible Controller."}
```

**Tâche 3**

```yaml
    - name: Télécharger et extraire node_exporter
      ansible.builtin.unarchive:
        src: https://github.com/prometheus/node_exporter/releases/download/v1.10.2/node_exporter-1.10.2.linux-amd64.tar.gz
        dest: /srv/atelier/restaure
```

```text
fatal: [db1.lab]: FAILED! => {"changed": false, "msg": "Unsupported option, an URI src (https://github.com/prometheus/node_exporter/releases/download/v1.10.2/node_exporter-1.10.2.linux-amd64.tar.gz) is only supported when remote_src is True"}
```

<details><summary>Réponse</summary>

1. `unarchive` ne crée pas son dossier de destination. Créez-le avant, avec
   `ansible.builtin.file` et `state: directory`.
2. Sans `remote_src: true`, `src:` est cherché sur le control node. L'archive
   est sur db1 : ajoutez `remote_src: true`.
3. Une URL ne marche qu'avec `remote_src: true`. C'est alors le managed node qui
   télécharge l'archive, sans passer par le control node.

</details>

## Exercice 7 : exclure un fichier

Ce playbook doit produire deux archives sans `c.txt` :

```yaml
---
- name: Exclure une note
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Archiver sans c.txt, avec exclude_path
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/sans-c-1.tar.gz
        format: gz
        mode: "0644"
        exclude_path:
          - /srv/atelier/notes/c.txt

    - name: Archiver sans c.txt, avec exclusion_patterns
      community.general.archive:
        path: /srv/atelier/notes/
        dest: /srv/atelier/archives/sans-c-2.tar.gz
        format: gz
        mode: "0644"
        exclusion_patterns:
          - c.txt
```

Jouez-le, puis listez les deux archives avec `tar tzf`. Laquelle contient
encore `c.txt` ?

<details><summary>Réponse</summary>

`sans-c-1.tar.gz` contient encore `a.txt`, `b.txt` et `c.txt`.
`sans-c-2.tar.gz` ne contient que `a.txt` et `b.txt`.

`exclude_path` retire des chemins de la liste donnée à `path:`, ou de ce que
produit un joker. Il ne regarde pas les fichiers trouvés en parcourant un
dossier. Avec `path: /srv/atelier/notes/*`, le même `exclude_path` aurait
marché. `exclusion_patterns` s'applique, lui, aux fichiers trouvés dans le
dossier.

</details>

## Nettoyage

```yaml
---
- name: Nettoyer l'atelier
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer l'atelier de db1
      ansible.builtin.file:
        path: /srv/atelier
        state: absent

    - name: Retirer l'archive rapatriée
      ansible.builtin.file:
        path: "{{ playbook_dir }}/files"
        state: absent
      delegate_to: localhost
      become: false
```

`delegate_to: localhost` joue la seconde tâche sur le control node, où l'archive
a été rapatriée. `dsoxlab clean modules-fichiers-archive-unarchive` retire aussi
`/srv/atelier` de db1.

## Questions de réflexion

1. Vous déployez une application livrée en `monapp-2.1.tar.gz`, dont tous les
   fichiers sont sous `monapp-2.1/`. Vous voulez `/opt/monapp/bin/monapp`.
   Quels `dest:` et `extra_opts:` choisissez-vous ?
2. Vous passez de `monapp-2.1.tar.gz` à `monapp-2.2.tar.gz`, avec
   `creates: /opt/monapp/bin/monapp` dans la tâche. Que se passe-t-il ?
3. Pour rapatrier un dossier entier de db1 sur le control node, pourquoi
   enchaîner `archive` puis `fetch` plutôt qu'un seul `fetch` ?

## Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## Pour aller plus loin

- `format: xz` compresse mieux que `gz`, mais plus lentement.
- `remove: true` supprime les sources après l'archivage : utile pour une
  rotation de logs, dangereux ailleurs.
- `list_files: true` sur `unarchive` ajoute au résultat de la tâche la liste des
  fichiers contenus dans l'archive.
- Lint :

  ```bash
  ansible-lint labs/modules-fichiers/archive-unarchive/challenge/solution.yml
  ```
