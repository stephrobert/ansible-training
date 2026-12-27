# Lab 17 — Lookups (récupérer des données externes)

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

🔗 [**Lookups Ansible : file, env, password, vars, hashi_vault**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/lookups/)

Un **lookup** récupère une donnée depuis une **source externe** au playbook : un
fichier local, une variable d'environnement, une commande shell, un mot de passe
généré, un secret stocké dans Vault. **Le lookup s'exécute sur la machine qui lance
`ansible-playbook`** (le control node), jamais sur l'hôte géré. C'est la grande
différence avec un module. La syntaxe : `{{ lookup('nom_du_plugin', arguments) }}`,
ou `query('nom_du_plugin', arguments)`, qui rend toujours une liste.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Lire** le contenu d'un fichier local avec `lookup('file', ...)`.
2. **Récupérer** une variable d'environnement avec `lookup('env', ...)`.
3. **Exécuter** une commande shell sur le control node avec `lookup('pipe', ...)`.
4. **Générer** un mot de passe via `lookup('password', ...)`.
5. **Distinguer** `lookup` (une valeur, ou un texte joint par des virgules) de `query` (toujours une liste).

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
mkdir -p labs/ecrire-code/lookups/files
```

## 📚 Exercice 1 — `lookup('file', ...)` lire un fichier local

Créez `labs/ecrire-code/lookups/files/welcome.txt` avec deux lignes :

```text
Bienvenue sur le lab
Lookups Ansible
```

Créez `labs/ecrire-code/lookups/lab.yml` :

```yaml
---
- name: Demo lookups
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Lire le fichier local et le poser sur db1
      ansible.builtin.copy:
        content: "{{ lookup('file', 'files/welcome.txt') }}"
        dest: /tmp/lookup-file.txt
        mode: "0644"
```

**Lancez**, puis lisez le fichier posé sur db1 :

```bash
ansible-playbook labs/ecrire-code/lookups/lab.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lookup-file.txt"
```

🔍 **Observation** : Ansible a lu `files/welcome.txt` **sur votre machine** et a
placé son texte dans `content:`. Le chemin relatif part du dossier du playbook,
pas du dossier d'où vous lancez la commande.

**Différence avec `copy: src:`** : `src:` envoie le fichier tel quel. `lookup('file')`
rend son texte, que vous pouvez insérer dans une variable ou un template.

**À vous** : remplacez `files/welcome.txt` par `files/absent.txt` et relancez.
Notez le message : `Unable to access the file 'files/absent.txt': File not found`.
L'erreur arrive au moment où la tâche s'exécute. Remettez ensuite le bon nom.

## 📚 Exercice 2 — `lookup('env', ...)` variable d'environnement

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: Lire USER sur le control node
      ansible.builtin.debug:
        msg: "Vous etes connecte en tant que {{ lookup('env', 'USER') }}"

    - name: Variable d env avec repli si absente
      ansible.builtin.debug:
        msg: "MY_DEPLOY_KEY = {{ lookup('env', 'MY_DEPLOY_KEY') | default('non defini', true) }}"
```

Relancez le playbook.

🔍 **Observation** : `USER` est votre compte sur le control node, pas un compte
de db1. `MY_DEPLOY_KEY` n'existe pas : `env` rend un **texte vide**, sans erreur.
`default('non defini', true)` traite ce texte vide comme absent.

**À vous** : relancez en définissant la variable pour une seule commande, et
vérifiez que la valeur s'affiche :

```bash
MY_DEPLOY_KEY=secret123 ansible-playbook labs/ecrire-code/lookups/lab.yml
```

## 📚 Exercice 3 — `lookup('pipe', ...)` exécuter une commande locale

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: Nom court du control node
      ansible.builtin.debug:
        msg: "Lance depuis {{ lookup('pipe', 'hostname -s') }}"

    - name: Date du deploiement dans un fichier
      ansible.builtin.copy:
        content: "Deploiement du {{ lookup('pipe', 'date +%F') }}\n"
        dest: /tmp/lookup-pipe.txt
        mode: "0644"
```

Relancez le playbook.

🔍 **Observation** : `pipe` exécute la commande dans un shell **du control node**
et rend sa sortie. Le play cible db1, mais `hostname -s` affiche le nom de votre
machine. La date est figée au moment de l'exécution.

**Sécurité** : la commande passe par un shell, qui interprète `$VAR`, `;` ou
`$(...)`. N'y collez jamais une valeur venue de l'extérieur. Si vous ne pouvez
pas l'éviter, passez-la par le filtre `quote`.

**À vous** : ajoutez une tâche qui affiche `{{ lookup('pipe', 'echo $HOME') }}`.
Le shell remplace `$HOME` par votre dossier personnel sur le control node.

## 📚 Exercice 4 — `lookup('password', ...)` générer un mot de passe

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: Generer ou relire le mot de passe de myapp
      ansible.builtin.set_fact:
        myapp_password: "{{ lookup('password', '/tmp/lookup-myapp-password.txt length=20 chars=ascii_letters,digits') }}"
      no_log: true

    - name: Poser le mot de passe sur db1
      ansible.builtin.copy:
        content: "DB_PASSWORD={{ myapp_password }}\n"
        dest: /tmp/lookup-password-marker.txt
        mode: "0600"
      no_log: true
```

Relancez le playbook **deux fois**, et comparez les deux empreintes du fichier
posé sur db1 :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sha256sum /tmp/lookup-password-marker.txt"
```

🔍 **Observation** :

- Au premier passage, `password` **génère** un mot de passe et l'écrit dans
  `/tmp/lookup-myapp-password.txt`, sur le control node.
- Ensuite, il **relit** ce fichier : l'empreinte ne change pas, et la tâche
  `copy` rend `ok` au lieu de `changed`.
- Ce fichier contient le mot de passe **en clair**. Ne le placez jamais dans
  un dépôt Git. Un collègue qui lance le playbook sans ce fichier génère un
  autre mot de passe.
- `no_log: true` empêche le mot de passe d'apparaître dans la sortie.

## 📚 Exercice 5 — `lookup` ou `query`

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: lookup lines
      ansible.builtin.debug:
        msg: "{{ lookup('lines', 'cat files/welcome.txt') }}"

    - name: query lines
      ansible.builtin.debug:
        msg: "{{ query('lines', 'cat files/welcome.txt') }}"
```

Relancez le playbook.

🔍 **Observation** :

- `query('lines', ...)` rend une **liste** : `['Bienvenue sur le lab', 'Lookups Ansible']`.
- `lookup('lines', ...)` rend un **texte** : les deux lignes jointes par une
  virgule, `Bienvenue sur le lab,Lookups Ansible`.

**Règle** : `query` pour un `loop:`, qui demande une liste. `lookup` pour
insérer une seule valeur dans un texte.

**À vous** : ajoutez une tâche qui boucle sur les lignes du fichier et affiche
chacune avec `msg: "Ligne : {{ item }}"`. Choisissez entre `lookup` et `query`
pour le `loop:`.

## 📚 Exercice 6 — Le piège : un lookup s'exécute **à chaque lecture**

Ajoutez ces tâches à la fin de `tasks:` :

```yaml
    - name: uuid, premiere lecture
      ansible.builtin.debug:
        msg: "uuid 1 : {{ lookup('pipe', 'uuidgen') }}"

    - name: uuid, seconde lecture
      ansible.builtin.debug:
        msg: "uuid 2 : {{ lookup('pipe', 'uuidgen') }}"
```

Relancez le playbook.

🔍 **Observation** : les deux UUID sont **différents**. Chaque `{{ lookup(...) }}`
relance la commande.

**À vous** : figez la valeur. Ajoutez une tâche `ansible.builtin.set_fact` qui
range `lookup('pipe', 'uuidgen')` dans `deploy_uuid`, puis deux tâches `debug`
qui affichent `{{ deploy_uuid }}`. Les deux affichent alors le même UUID.

## 🔍 Observations à noter

- **Un lookup s'exécute sur le control node**, jamais sur l'hôte géré.
- **`query` rend toujours une liste** ; `lookup` joint plusieurs valeurs par des virgules.
- **`lookup('file', ...)`** = le texte d'un fichier local, chemin relatif au playbook.
- **`lookup('env', ...)`** = une variable d'environnement du control node, vide si absente.
- **`lookup('pipe', ...)`** = la sortie d'une commande passée à un shell local.
- **`lookup('password', ...)`** = un mot de passe généré une fois, puis relu dans son fichier.
- **Un lookup est relancé à chaque lecture** : `set_fact` fige sa valeur.

## 🤔 Questions de réflexion

1. Vous voulez injecter le **commit SHA git** courant dans un fichier déployé sur
   tous les managed nodes pour traçabilité. Lookup `file`, `env`, ou `pipe` ?

2. `lookup('password', '~/secrets.txt')` génère un mot de passe persisté. Quelle
   est la **conséquence** si plusieurs développeurs utilisent ce playbook depuis
   leur machine ? (indice : le fichier est local au control node).

3. Vous voulez lire `/etc/passwd` du **managed node** dans une variable Ansible.
   `lookup('file', '/etc/passwd')` ne marche pas (lit côté control node). Quelle
   est l'alternative ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`lookup('hashi_vault', 'secret=...')`** : récupérer un secret depuis HashiCorp
  Vault. Authentification via `VAULT_TOKEN` env var.
- **`lookup('csvfile', ...)`** : extraction d'une cellule dans un CSV — pratique
  pour des configs métier en spreadsheet.
- **`lookup('template', ...)`** : rendre un template Jinja2 sans le déployer —
  utile pour pré-calculer un fichier qu'on injecte ailleurs.
- **`lookup('vars', 'dynamic_var_name')`** : déréférencer une variable dont le
  nom est lui-même dynamique (équivalent `vars[var_name]`).
- **Plugin custom** : on peut écrire son propre lookup en Python (`plugins/lookup/mon_lookup.py`).

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/lookups/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/lookups/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/lookups/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-file.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-pipe.txt state=absent"
ansible db1.lab -b -m ansible.builtin.file -a "path=/tmp/lookup-password-marker.txt state=absent"
rm /tmp/lookup-myapp-password.txt
```

La dernière commande retire le mot de passe en clair laissé sur votre machine.
