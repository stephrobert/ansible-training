# Prouver que la chaîne de sauvegarde et de restauration fonctionne

## La situation

**db1.lab** porte un répertoire de données qui n'a jamais été sauvegardé, et le
plan de reprise affirme que la procédure de restauration est « documentée ».
Personne ne l'a jamais exécutée. Votre responsable veut la chaîne complète
démontrée de bout en bout avant l'audit : produire une archive, la restaurer
ailleurs, et montrer que les deux côtés concordent. Le tout doit tourner depuis
**control-node.lab**, en playbook qu'un cron pourrait rejouer chaque nuit sans
malmener le disque.

Votre mission :

1. Mettre en place les données source sur **db1.lab** dans `/opt/data-source/`,
   puis en produire l'archive compressée **`/opt/backup/data.tar.gz`**.
2. Restaurer cette archive dans **`/opt/restored/`**, les fichiers directement
   dans ce dossier, sans sous-dossier. L'archive se trouve **sur le managed
   node**, pas sur votre control node.
3. Rendre le playbook **idempotent** : un test le rejoue, et ce second passage
   doit afficher `changed=0` partout.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/archive-unarchive/

## Challenge : `archive` + `unarchive` (sauvegarder et restaurer)

### Objectif

Sur **db1.lab**, démontrer la chaîne complète :

1. **Préparer** : créer `/opt/data-source/` avec 3 fichiers
   `file1.txt`, `file2.txt`, `file3.txt` (contenu `Donnee 1`, `Donnee 2`,
   `Donnee 3`).
2. **Archiver** : produire `/opt/backup/data.tar.gz` (format `gz`) à partir du
   dossier source.
3. **Extraire** : restaurer l'archive dans `/opt/restored/`, de sorte que
   `/opt/restored/file1.txt` existe.

### Modules clés

- `community.general.archive` : crée une archive (`.tar.gz`, `.zip`, etc.).
- `ansible.builtin.unarchive` : extrait une archive, livré avec `ansible-core`.

> Le module `archive` vit dans **`community.general`**, pas dans
> `ansible.builtin`. `ansible.builtin.archive` ne renvoie pas d'erreur : le
> routage d'ansible-core le redirige sans rien dire. Votre playbook tourne, et
> `ansible-lint --profile production` le rejette quand même (règle
> `fqcn[canonical]`).

### Squelette

```yaml
---
- name: Challenge - archive + unarchive
  hosts: db1.lab
  become: true

  tasks:
    # Préparation
    - name: Répertoire source
      ansible.builtin.file:
        path: /opt/data-source
        state: directory
        mode: "0755"

    - name: Trois fichiers de données
      ansible.builtin.copy:
        content: "Donnee {{ item }}\n"
        dest: "/opt/data-source/file{{ item }}.txt"
        mode: "0644"
      loop: ???

    # Archivage
    - name: Répertoire de backup
      ansible.builtin.file:
        path: /opt/backup
        state: directory
        mode: "0755"

    - name: Archiver le dossier source
      community.general.archive:
        path: ???
        dest: ???
        format: ???
        mode: "0644"

    # Extraction
    - name: Répertoire pour extraction
      ansible.builtin.file:
        path: /opt/restored
        state: directory
        mode: "0755"

    - name: Extraire l'archive
      ansible.builtin.unarchive:
        src: ???
        dest: ???
        remote_src: ???
```

**Pièges** :

> - **`remote_src:`** : sans `true`, `unarchive` cherche l'archive sur le
>   control node, et la tâche échoue.
> - **Le slash final de `path:`** décide si l'archive garde le dossier
>   `data-source/`. Listez-la avec `tar tzf` avant de la restaurer.
> - **`creates:`** n'est pas nécessaire pour que la restauration converge :
>   `unarchive` compare déjà l'archive aux fichiers extraits. Avec `creates:`,
>   la tâche est sautée tant que le fichier existe, même quand l'archive change.
> - **`archive`** est dans **`community.general`**, pas `ansible.builtin`.

### Lancement

```bash
ansible-playbook labs/modules-fichiers/archive-unarchive/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "ls -la /opt/data-source /opt/backup /opt/restored"
```

Rejouez le playbook : le récapitulatif doit afficher `changed=0`.

### Validation automatisée

```bash
pytest -v labs/modules-fichiers/archive-unarchive/challenge/tests/
```

### Remise à zéro

```bash
dsoxlab clean modules-fichiers-archive-unarchive
```

### Pour aller plus loin

- **`format: zip`, `bz2`, `xz`** : autres formats.
- **`exclusion_patterns:`** sur `archive` : exclure des fichiers trouvés dans le
  dossier (par exemple `*.log`).
- **Sauvegarde horodatée** :

  ```yaml
  dest: "/opt/backup/data-{{ ansible_facts['date_time']['iso8601_basic_short'] }}.tar.gz"
  ```

  Une archive datée à chaque passage : ce n'est plus idempotent, mais c'est ce
  qu'on veut pour garder un historique.
- **Lint** :

  ```bash
  ansible-lint labs/modules-fichiers/archive-unarchive/challenge/solution.yml
  ```
