# Collecter l'inventaire OS avant la fenêtre de migration

## La situation

La direction veut savoir exactement quelle version de distribution tourne sur
chaque serveur avant de valider le plan de migration, et « j'ai vérifié, ils
sont tous pareils » ne vaut pas preuve. Il vous faut le `/etc/os-release` brut
de chaque managed node, rangé sur **control-node.lab** sous un nom prévisible,
prêt à être comparé et joint au plan. Des captures d'écran de sessions SSH ne
font pas un inventaire : la collecte doit être rejouable quand le parc
grossira.

Votre mission :

1. Rapatrier **`/etc/os-release`** depuis **web1.lab** et **db1.lab** vers le
   control node, chacun atterrissant dans un **fichier à plat nommé d'après son
   hostname court** (pas de sous-arbre par hôte, pas de suffixe `.lab`).
2. Marquer **web1.lab** avec un fichier d'identité de lab, puis rapatrier ce
   fichier lui aussi : le même play pousse et récupère.
3. Faire **dériver les chemins de destination de l'inventaire**, et non d'une
   liste de hostnames écrite à la main.
4. Rendre un playbook **idempotent** : un test le rejoue, et ce second passage
   doit afficher `changed=0` partout.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-fetch/

## 🎯 Challenge — Collecter `os-release` avec `fetch:`

### ✅ Objectif

`fetch:` est l'**inverse** de `copy:` : il rapatrie un fichier du **managed
node** vers le **control node**. Ce challenge le démontre sur **2 hôtes**.

### 🧩 Tâches

#### Play 1 — Collecte sur web1 ET db1

Cible : `hosts: web1.lab,db1.lab` (2 hôtes en pattern explicite).

Pour chaque hôte, **rapatrier `/etc/os-release`** dans un fichier local
nommé d'après le hostname court (sans `.lab`) :

| Hôte | Fichier collecté côté control node |
| --- | --- |
| `web1.lab` | `collected/web1-os-release.txt` |
| `db1.lab` | `collected/db1-os-release.txt` |

`collected/` est le dossier de la **racine du dépôt**, pas un dossier à côté de
votre playbook : un `dest:` relatif part du dossier du playbook, et les tests ne
le trouveraient pas. Ancrez la destination sur l'inventaire, comme dans
l'exercice 3 du cours.

#### Play 2 — Tag spécifique web1

Cible : `hosts: web1.lab` uniquement.

1. Écrire (`copy: content:`) le fichier `/etc/lab-tag.txt` sur web1 avec le
   contenu `RHCE-LAB-2026`.
2. Le rapatrier (`fetch:`) côté control node dans `collected/web1-tag.txt`,
   le même dossier `collected/` à la racine du dépôt.

### 🧩 Bloqué ?

```bash
dsoxlab hint modules-fichiers-fetch
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧩 Squelette

```yaml
---
- name: Play 1 - collecte os-release sur 2 hôtes
  hosts: web1.lab,db1.lab
  become: true

  tasks:
    - name: Rapatrier /etc/os-release dans collected/ à la racine du dépôt
      ansible.builtin.fetch:
        src: ???
        dest: ???
        flat: ???

- name: Play 2 - tag spécifique web1
  hosts: web1.lab
  become: true

  tasks:
    - name: Écrire /etc/lab-tag.txt
      ansible.builtin.copy:
        content: ???
        dest: ???
        mode: "0644"

    - name: Rapatrier le tag
      ansible.builtin.fetch:
        src: ???
        dest: ???
        flat: ???
```

> 💡 **Pièges** :
>
> - **`fetch:`** copie **du managed node vers le control node** (inverse
>   de `copy:`). Pour les sauvegardes, audits, debug.
> - **`flat: true`** : pas de sous-dossier par hôte (le fichier est posé
>   directement dans `dest`). Sans, `dest/<hostname>/<src>` est créé.
> - **`fail_on_missing`** vaut `true` par défaut : un fichier source absent
>   fait échouer la tâche.
> - **`dest:` relatif** : il part du dossier du playbook, pas de la racine du
>   dépôt.
> - **`dest/<hostname>/`** : permet de différencier les fetch de plusieurs
>   hôtes. Ne pas combiner avec `flat: true`.

### 🚀 Lancement

```bash
ansible-playbook labs/modules-fichiers/fetch/challenge/solution.yml
ls -la collected/
cat collected/web1-tag.txt
```

### 🧪 Validation automatisée

```bash
pytest -v labs/modules-fichiers/fetch/challenge/tests/
```

Le test inspecte des fichiers **côté control node** (pas testinfra/SSH).

### 🧹 Reset

```bash
dsoxlab clean modules-fichiers-fetch
```

### 💡 Pour aller plus loin

- **`fetch: flat: false`** (défaut) : Ansible crée
  `dest/<hostname>/<chemin_complet>`. Utile pour préserver l'arborescence
  d'origine lors d'un audit multi-host.
- **Cas d'usage typique** : collecte de logs, dump de configs, snapshots
  pré-déploiement. Combinez avec `synchronize:` pour des dossiers entiers.
- **Lint** :

   ```bash
   ansible-lint labs/modules-fichiers/fetch/challenge/solution.yml
   ```
