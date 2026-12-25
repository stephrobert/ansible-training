# Lab 56 — Patterns d'hôtes (`web*`, `&prod`, `:`, `!`)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```

## 🧠 Rappel

🔗 [**Patterns d'hôtes Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/patterns-hotes/)

**`--limit`** et les opérateurs de pattern permettent de cibler **précisément** les hôtes voulus sans toucher au playbook. Quatre opérateurs essentiels :

| Opérateur | Effet | Exemple |
|---|---|---|
| **`:`** | Union (OU logique) | `webservers:dbservers` = web1 + web2 + db1 |
| **`:&`** | Intersection (ET logique) | `webservers:&staging` = web1 (présent dans les 2) |
| **`:!`** | Exclusion | `webservers:!web1.lab` = web2 |
| **`*`** | Wildcard | `web*.lab` = web1.lab + web2.lab |

À l'examen RHCE, savoir cibler avec précision est **indispensable** pour ne pas exécuter une tâche dangereuse sur le mauvais host.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lister les hôtes ciblés par un pattern via **`--list-hosts`** (sans rien exécuter).
2. Combiner **union**, **intersection**, **exclusion** dans un même pattern.
3. Utiliser des **wildcards** (`*`) pour matcher des noms.
4. Appliquer **`--limit`** sur un playbook pour réduire la portée.
5. Comprendre l'**ordre de priorité** des opérateurs.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING/labs/inventaires/patterns-hotes
ansible-inventory -i inventory/hosts.yml --graph
```

L'inventaire de ce lab a **6 groupes** : `webservers`, `dbservers`, `prod` (parent), `staging`, `monitoring`, plus le `@ungrouped` automatique. Certains hôtes appartiennent à **plusieurs groupes** — c'est ça qui rend les intersections intéressantes.

## ⚙️ Arborescence cible

```text
labs/inventaires/patterns-hotes/
├── README.md           ← ce fichier
├── inventory/
│   └── hosts.yml       ← inventaire avec hôtes multi-groupes
└── challenge/
    ├── README.md
    ├── solution.yml    ← le playbook que vous écrivez pour le challenge
    └── tests/
        └── test_functional.py
```

## 📚 Exercice 1 — Découvrir l'inventaire

```bash
ansible-inventory -i inventory/hosts.yml --graph
```

Notez l'appartenance multiple : **`web1.lab`** est dans `webservers`, `prod` (via children), et `staging`. **`db1.lab`** est dans `dbservers`, `prod`, et `monitoring`.

🔍 **Observation** : Ansible permet à un host d'être dans **autant de groupes** que vous voulez. C'est ce qui rend les intersections puissantes.

## 📚 Exercice 2 — Pattern `all`

```bash
ansible all -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `web2.lab`, `db1.lab`. **`all`** est le groupe racine implicite.

## 📚 Exercice 3 — Union avec `:`

```bash
ansible 'webservers:dbservers' -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `web2.lab`, `db1.lab`. L'**union** retourne tous les hôtes des deux groupes.

🔍 **Observation** : mettez toujours le pattern entre **quotes simples**. Sans elles, le shell lit `&` comme une mise en arrière-plan, `!` comme un rappel de l'historique et `*` comme un joker de noms de fichiers, avant même qu'Ansible voie le pattern.

## 📚 Exercice 4 — Intersection avec `:&`

```bash
ansible 'webservers:&staging' -i inventory/hosts.yml --list-hosts
```

Sortie : **`web1.lab`** uniquement. **L'intersection** retourne les hôtes présents **dans les deux** groupes. `web1.lab` est dans `webservers` ET dans `staging`. `web2.lab` est dans `webservers` mais **pas** dans `staging` → exclu.

🔍 **Observation** : pattern précieux pour des actions **chirurgicales** — par exemple, déployer un patch uniquement sur les machines qui sont **à la fois** webservers ET en staging.

## 📚 Exercice 5 — Exclusion avec `:!`

```bash
ansible 'webservers:!web1.lab' -i inventory/hosts.yml --list-hosts
```

Sortie : **`web2.lab`** uniquement. **`!web1.lab`** retire `web1.lab` du groupe.

```bash
ansible 'all:!dbservers' -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `web2.lab`. Tous **sauf** les dbservers.

## 📚 Exercice 6 — Wildcards

```bash
ansible 'web*.lab' -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `web2.lab`. Le **wildcard `*`** matche n'importe quelle suite de caractères.

```bash
ansible '*1.lab' -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `db1.lab`. Tous les hôtes qui finissent par `1.lab`.

## 📚 Exercice 7 — Combinaisons complexes

```bash
ansible 'prod:!monitoring' -i inventory/hosts.yml --list-hosts
```

Sortie : `web1.lab`, `web2.lab`. Tous les hôtes de prod **sauf** ceux dans monitoring (db1).

```bash
ansible 'webservers:dbservers:!staging' -i inventory/hosts.yml --list-hosts
```

Sortie : `web2.lab`, `db1.lab`. Union de webservers et dbservers, **moins** ceux dans staging (web1).

Écrivez maintenant les mêmes termes dans un autre ordre :

```bash
ansible '!staging:webservers:dbservers' -i inventory/hosts.yml --list-hosts
```

Sortie : `web2.lab`, `db1.lab`, le même résultat. Lu de gauche à droite, ce pattern retirerait `staging` d'une liste encore vide, puis ajouterait `webservers` et `dbservers` : `web1.lab` reviendrait.

🔍 **Observation** : l'ordre d'écriture ne compte pas. Ansible fait d'abord l'**union** de tous les termes simples, puis garde les hôtes de chaque `:&`, puis retire ceux de chaque `:!`. Pour des patterns complexes, **testez avec `--list-hosts`** avant de lancer le vrai playbook.

## 📚 Exercice 8 — `--limit` sur un playbook

`--limit` applique un pattern **par-dessus** la cible déjà choisie. Essayez-le sur une commande ad hoc qui vise `all` :

```bash
ansible all -i inventory/hosts.yml --limit 'prod:!monitoring' --list-hosts
```

Sortie : `web1.lab`, `web2.lab`. La commande vise `all`, mais `--limit` réduit à ce que le pattern garde. Sur un playbook qui déclare `hosts: all`, `--limit` agit de la même façon : c'est ce que demande le challenge.

## 🔍 Observations à noter

- **Idempotence** : un second run de votre solution doit afficher `changed=0`
  partout dans le `PLAY RECAP`. C'est le signal mécanique d'un playbook
  conforme aux bonnes pratiques.
- **FQCN explicite** : préférez toujours `ansible.builtin.<module>` (ou la
  collection appropriée) plutôt que le nom court — `ansible-lint --profile
  production` le vérifie.
- **Convention de ciblage** : le playbook du challenge déclare `hosts: all`, et le
  périmètre passe par `--limit` au lancement. Le YAML ne change pas d'un périmètre à l'autre.
- **Reset isolé** : `dsoxlab clean <id-du-lab>` à la racine du lab désinstalle proprement
  ce que la solution a posé pour pouvoir rejouer le scénario.

## 🤔 Questions de réflexion

1. Quelle commande lancera une tâche sur **tous les serveurs sauf `web1.lab` et `db1.lab`** ?
2. Comment cibler **uniquement les hôtes présents dans `prod` ET dans `monitoring`** ?
3. Si vous avez 50 webservers nommés `web01` à `web50`, comment cibler **uniquement `web10` à `web20`** ? (Indice : dans un pattern, les crochets ne sont pas une plage ; regardez `~` et la position dans un groupe.)

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) demande d'écrire un playbook qui vise `hosts: all` et pose un fichier marqueur. Le test le lance avec trois `--limit` différents et vérifie que seuls les hôtes attendus portent le marqueur. Tests automatisés via `pytest+testinfra` :

```bash
pytest -v challenge/tests/
```

## 💡 Pour aller plus loin

- **Crochets dans un pattern** : `web[01:05].lab` n'est pas une plage. Sur l'inventaire du lab, il ne vise que `web1.lab`, et `web[1:2].lab` vise `web1.lab` et `web2.lab` : les crochets se comportent comme une liste de caractères. La plage `[01:05]` ne s'écrit que dans l'inventaire. Dans un pattern, on vise une position dans un groupe : `webservers[0]` donne `web1.lab`, `webservers[0:1]` donne les deux, borne de fin comprise.
- **Regex** : préfixer par `~` (`~web[1-3]\.lab`) — peu utilisé mais existe.
- **`ansible-inventory -i ... --list --limit '...'`** : montre le résultat d'un pattern sans exécuter.
- **Ordre de traitement** : `:` est un OU, `:&` est un ET, `:!` est un SAUF. Ansible traite d'abord les `:`, puis les `:&`, puis les `:!`, quel que soit l'ordre d'écriture.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `challenge/solution.yml`
avec **`ansible-lint`**, depuis le dossier du lab :

```bash
ansible-lint challenge/solution.yml
ansible-lint --profile production challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un
> hook pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
