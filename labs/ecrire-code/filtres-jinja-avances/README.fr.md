# Lab 27 — Filtres Jinja2 avancés (`regex`, `b64`, `flatten`, `hash`, `password_hash`, `json_query`)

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

🔗 [**Filtres Jinja2 avancés Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/filtres-jinja/)

Au-delà des **filtres essentiels** (`default`, `combine`, `selectattr`, `map`),
Ansible fournit des filtres pour des cas plus précis :

- **`regex_search` / `regex_findall` / `regex_replace`** : extraire ou remplacer
  du texte avec une expression régulière.
- **`b64encode` / `b64decode`** : encodage Base64, pour un en-tête HTTP ou un
  Secret Kubernetes.
- **`flatten`** : aplatir une liste de listes.
- **`hash`** : empreinte d'un texte (SHA1, SHA256…).
- **`password_hash`** : mot de passe haché au format de `/etc/shadow`.
- **`json_query`** (collection `community.general`) : extraire des données d'un
  JSON avec la syntaxe JMESPath.
- **`ipaddr`** (collection `ansible.utils`) : manipuler des adresses IP et des
  réseaux.

Tous ces filtres s'exécutent sur le **nœud de contrôle**, jamais sur les cibles.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Extraire** une partie d'un texte avec `regex_search` et `regex_findall`.
2. **Encoder** un secret en Base64 pour un manifest Kubernetes ou un en-tête.
3. **Aplatir** une liste imbriquée avec `flatten` et calculer une empreinte avec `hash`.
4. **Hacher** un mot de passe utilisateur avec `password_hash('sha512')`.
5. **Filtrer** un JSON avec `json_query` et manipuler des réseaux avec `ipaddr`.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ping
ansible-galaxy collection install -r requirements.yml --no-deps
```

## 📚 Exercice 1 — `regex_search` : extraire une partie d'un texte

Créez `labs/ecrire-code/filtres-jinja-avances/lab.yml` :

```yaml
---
- name: Demo filtres avances
  hosts: db1.lab
  gather_facts: true
  tasks:
    - name: Extraire la version majeure
      ansible.builtin.debug:
        msg: "Major : {{ ansible_facts['distribution_version'] | regex_search('^(\\d+)\\.', '\\1') | first }}"

    - name: Extraire l IP depuis un texte libre
      vars:
        log_line: "Connection from 192.168.1.42 on port 22"
      ansible.builtin.debug:
        msg: "IP detectee : {{ log_line | regex_search('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"

    - name: Extraire toutes les IPs d un texte
      vars:
        log_text: "Source 10.0.0.1 dest 192.168.1.42 then 172.16.0.5"
      ansible.builtin.debug:
        msg: "IPs : {{ log_text | regex_findall('\\d+\\.\\d+\\.\\d+\\.\\d+') }}"
```

**Lancez** :

```bash
ansible-playbook labs/ecrire-code/filtres-jinja-avances/lab.yml
```

🔍 **Observation** : `Major : 9`, `IP detectee : 192.168.1.42`, puis la liste
des trois adresses.

- `regex_search('motif')` rend la **première** correspondance, ou `None` s'il
  n'y en a aucune.
- Avec un groupe et `'\\1'`, il rend une **liste** des groupes capturés : d'où
  le `| first`.
- `regex_findall('motif')` rend **toutes** les correspondances, en liste.

**Échappement** : entre guillemets doubles, YAML transforme `\\` en `\`. On
écrit donc `\\d` pour que l'expression régulière reçoive `\d`.

## 📚 Exercice 2 — `regex_replace` : remplacer

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo regex_replace
      vars:
        fqdn: "web1.lab.example.com"
      block:
        - name: Extraire le nom court
          ansible.builtin.debug:
            msg: "{{ fqdn | regex_replace('\\..*$', '') }}"

        - name: Remplacer les deux derniers elements du domaine
          ansible.builtin.debug:
            msg: "{{ fqdn | regex_replace('\\.[^.]+\\.[^.]+$', '.prod.example.com') }}"
```

Relancez le playbook.

🔍 **Observation** : la première tâche affiche `web1`, la seconde
`web1.lab.prod.example.com` : le motif ne visait que `.example.com`, les deux
derniers éléments. `regex_replace('motif', 'remplacement')` remplace **toutes**
les correspondances, comme `re.sub` en Python.

**À vous** : ajoutez une tâche qui transforme `fqdn` en `web1.prod.example.com`
en remplaçant tout ce qui suit le premier point.

## 📚 Exercice 3 — `b64encode` / `b64decode`

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo base64
      vars:
        secret: "p@ssw0rd-very-secret-2026"
      block:
        - name: Encoder
          ansible.builtin.debug:
            msg: "{{ secret | b64encode }}"

        - name: Decoder
          ansible.builtin.debug:
            msg: "{{ 'cEBzc3cwcmQtdmVyeS1zZWNyZXQtMjAyNg==' | b64decode }}"

        - name: Generer un manifest Kubernetes Secret
          ansible.builtin.copy:
            content: |
              apiVersion: v1
              kind: Secret
              metadata:
                name: db-credentials
              type: Opaque
              data:
                password: {{ secret | b64encode }}
            dest: /tmp/secret.yml
            mode: "0600"
```

Relancez le playbook, puis lisez le manifest :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/secret.yml"
```

🔍 **Observation** : l'encodage donne `cEBzc3cwcmQtdmVyeS1zZWNyZXQtMjAyNg==`, et
le décodage rend le texte d'origine. Kubernetes attend les valeurs de `data:`
en Base64. Base64 n'est **pas** un chiffrement : n'importe qui le décode. Le
fichier reste donc en `0600`.

## 📚 Exercice 4 — `flatten` : aplatir une liste de listes

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo flatten
      vars:
        nested: [[80, 443], [8080, [9090, 9100]]]
      block:
        - name: Aplatir tous les niveaux
          ansible.builtin.debug:
            msg: "{{ nested | flatten }}"

        - name: Aplatir un seul niveau
          ansible.builtin.debug:
            msg: "{{ nested | flatten(levels=1) }}"
```

Relancez le playbook.

🔍 **Observation** : sans argument, `flatten` descend **tous** les niveaux et
rend `[80, 443, 8080, 9090, 9100]`. Avec `levels=1`, il n'en défait qu'un et
rend `[80, 443, 8080, [9090, 9100]]`.

**À vous** : avec trois listes de services `[nginx, redis]`, `[postgresql]` et
`[redis, haproxy]`, écrivez une tâche qui affiche une seule liste **sans
doublon**. Enchaînez `flatten` et `unique`.

## 📚 Exercice 5 — `hash` : calculer une empreinte

Ajoutez cette tâche à la fin de `tasks:` :

```yaml
    - name: Demo hash
      ansible.builtin.debug:
        msg:
          - "sans argument : {{ 'release-2.4.1' | hash }}"
          - "sha1 : {{ 'release-2.4.1' | hash('sha1') }}"
          - "sha256 : {{ 'release-2.4.1' | hash('sha256') }}"
```

Relancez le playbook deux fois.

🔍 **Observation** : les deux premières lignes sont identiques : sans argument,
`hash` utilise `sha1`. La ligne `sha256` vaut
`e80a0bba7226b3800071093bb3bd8490f38aff7907cb1a4717172708bac0f505`, et ne
change pas d'une exécution à l'autre : le même texte donne toujours la même
empreinte. C'est utile pour fabriquer un identifiant stable, pas pour un mot
de passe.

## 📚 Exercice 6 — `password_hash` : hacher un mot de passe

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo password_hash
      vars:
        plain_password: "MotDePasseUtilisateur"
      block:
        - name: Hash SHA-512 sans salt
          ansible.builtin.debug:
            msg: "{{ plain_password | password_hash('sha512') }}"

        - name: Hash SHA-512 avec un salt fixe
          ansible.builtin.debug:
            msg: "{{ plain_password | password_hash('sha512', 'saltalice2024') }}"
```

Relancez le playbook deux fois et comparez les hashs.

🔍 **Observation** : les deux hashs commencent par `$6$`, le format SHA-512 de
`/etc/shadow` que le module `ansible.builtin.user` attend dans `password:`.

- **Sans salt**, Ansible en tire un au hasard à chaque appel : le premier hash
  change à chaque exécution, et le module `user` signale `changed` à chaque fois.
- **Avec un salt fixe**, le second hash est identique d'une exécution à l'autre.

Le salt n'accepte que des lettres, des chiffres, `.` et `/`. Choisissez-en un
**par compte** : un salt commun donne le même hash à deux comptes qui ont le
même mot de passe. Le mot de passe lui-même vient d'une variable chiffrée avec
Ansible Vault, et la tâche porte `no_log: true` :

```yaml
- name: Definir le mot de passe d alice
  become: true
  ansible.builtin.user:
    name: alice
    password: "{{ alice_password | password_hash('sha512', 'saltalice2024') }}"
  no_log: true
```

L'autre solution est `update_password: on_create` : le mot de passe n'est posé
qu'à la création du compte.

## 📚 Exercice 7 — `json_query` (équivalent de `jq`)

`json_query` navigue dans un JSON avec la syntaxe **JMESPath**. Ajoutez ce bloc
à la fin de `tasks:` :

```yaml
    - name: Demo json_query
      vars:
        response:
          items:
            - { id: 1, name: alice, roles: [admin, dev] }
            - { id: 2, name: bob, roles: [dev] }
            - { id: 3, name: charlie, roles: [admin] }
            - { id: 4, name: dave, roles: [readonly] }
      block:
        - name: Extraire les noms des admins
          ansible.builtin.debug:
            msg: "{{ response | community.general.json_query(\"items[?contains(roles, 'admin')].name\") }}"

        - name: Extraire les ids et noms
          ansible.builtin.debug:
            msg: "{{ response | community.general.json_query('items[*].{id: id, name: name}') }}"
```

Relancez le playbook.

🔍 **Observation** : la première tâche affiche `['alice', 'charlie']`.
`items[?contains(roles, 'admin')].name` se lit : dans `items`, garder les
éléments dont `roles` contient `admin`, puis prendre `name`. On s'en sert pour
lire la réponse JSON d'une API appelée avec `uri:`.

**Le même résultat en Jinja2** : `response['items'] | selectattr('roles',
'contains', 'admin') | map(attribute='name') | list`, souvent plus lisible sur
les cas simples.

## 📚 Exercice 8 — `ipaddr` (adresses IP et réseaux)

Ajoutez ce bloc à la fin de `tasks:` :

```yaml
    - name: Demo ipaddr (collection ansible.utils)
      vars:
        network: "192.168.1.0/24"
      block:
        - name: Premiere IP utilisable
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('first_usable') }}"

        - name: Derniere IP utilisable
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('last_usable') }}"

        - name: Nombre d adresses
          ansible.builtin.debug:
            msg: "{{ network | ansible.utils.ipaddr('size') }}"

        - name: Verifier si une IP est dans le reseau
          ansible.builtin.debug:
            msg: "192.168.1.42 dans {{ network }} : {{ '192.168.1.42' | ansible.utils.ipaddr(network) }}"

        - name: Reseau /16 qui contient ce /24
          ansible.builtin.debug:
            msg: "{{ (network | split('/'))[0] | ansible.utils.ipsubnet(16) }}"
```

Relancez le playbook.

🔍 **Observation** : `192.168.1.1`, `192.168.1.254`, `256`, puis
`192.168.1.42 dans 192.168.1.0/24 : 192.168.1.42` et `192.168.0.0/16`. Une
adresse hors du réseau testé rend une chaîne vide avec `ipaddr(network)`.

**Le réseau parent ne se demande pas à `ipaddr`.** `ipaddr('network/16')`
n'existe pas : le filtre échoue sur `unsupported operand type(s) for +:
'NoneType' and 'str'`. `ipsubnet(16)` appliqué au CIDR échoue aussi
(`Requested subnet size of 16 is invalid`), parce qu'il cherche un /16
**dans** le /24. On lui donne donc l'adresse seule, sans son préfixe.

## 📚 Exercice 9 — Le piège : les filtres hors de `ansible-core`

`json_query` vient de **`community.general`** et `ipaddr` de
**`ansible.utils`** : `ansible-core` seul n'inclut ni l'une ni l'autre. Le
`requirements.yml` du dépôt les déclare, d'où la commande de la préparation :

```bash
ansible-galaxy collection install -r requirements.yml --no-deps
```

**La collection ne suffit pas.** Ces filtres importent une bibliothèque
Python : `jmespath` pour `json_query`, `netaddr` pour `ipaddr` et `ipsubnet`.
Elle doit être installée dans **le Python d'ansible-core**, pas dans celui du
système. Sans elle, le filtre échoue sur `You need to install "jmespath" prior
to running json_query filter` ou sur `Failed to import the required Python
library (netaddr)`. Le `mise.toml` du dépôt les installe avec ansible-core
(`mise install`). Si vous avez installé ansible-core autrement, ajoutez-les au
même environnement, par exemple `pipx inject ansible-core jmespath netaddr`.

**Convention** : écrivez **toujours** le nom complet d'un filtre qui ne vient
pas d'`ansible-core` : `community.general.json_query`, `ansible.utils.ipaddr`.

## 🔍 Observations à noter

- **`regex_search('motif', '\\1')`** = extraction d'un groupe capturé, rendu en liste.
- **`b64encode`** / **`b64decode`** = Base64, un encodage et non un chiffrement.
- **`flatten`** aplatit tous les niveaux ; **`flatten(levels=1)`** un seul.
- **`hash`** = empreinte stable, `sha1` par défaut.
- **`password_hash('sha512', salt)`** = hash compatible `/etc/shadow`,
  reproductible avec un salt fixe par compte.
- **`json_query`** (community.general) et **`ipaddr`** (ansible.utils) exigent
  leur collection et une bibliothèque Python (`jmespath`, `netaddr`).

## 🤔 Questions de réflexion

1. Vous voulez générer un manifest Kubernetes `Secret` à partir de variables
   `username` et `password`. Quel pipeline de filtres ?

2. `password_hash('sha512')` génère un hash différent à chaque exécution sans
   salt fixe. Pourquoi est-ce un problème d'**idempotence** pour le module
   `user:` ? Quelles sont les deux solutions ?

3. Vous lisez un JSON volumineux (sortie d'une API REST). Quand préférer
   `json_query` (JMESPath) à `selectattr` + `map` (Jinja2) ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`urlencode`** : encoder un texte pour le placer dans une URL.
- **`from_yaml` / `to_yaml`** : passer d'un texte YAML à une structure, et
  inversement ; utile pour lire la sortie d'un `command:`.
- **Filtre personnalisé** : on peut écrire son propre filtre Python dans
  `filter_plugins/`. À réserver aux cas que les filtres officiels ne couvrent pas.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/filtres-jinja-avances/lab.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/filtres-jinja-avances/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/filtres-jinja-avances/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/secret.yml state=absent"
```
