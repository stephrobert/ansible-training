# Lab 59 — Variables `defaults/` vs `vars/` dans un rôle

> 💡 **Pré-requis** : 4 VMs du lab répondent au ping Ansible.
>
> ```bash
> ansible all -m ansible.builtin.ping
> ```

## 🧠 Rappel

🔗 [**Variables defaults vs vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/variables-defaults-vars/)

Un rôle Ansible expose des **variables d'entrée** que l'utilisateur peut paramétrer. Deux dossiers pour ça :

- **`defaults/`** : valeurs par défaut, **surchargeables**. Niveau **2** sur 22 dans la précédence Ansible (très bas).
- **`vars/`** : constantes internes. Niveau **15** sur 22 : le `vars:` du play (niveau 12) ne les remplace pas.

Deux façons d'appeler le rôle passent pourtant au-dessus de `vars/` :

- un `vars:` posé **sous** `- role:`. Ansible l'applique juste après `vars/main.yml`, à l'étape du niveau 15 : il bat `vars/`, mais un `vars:` de tâche ou un `set_fact` le battent encore ;
- `--extra-vars` (`-e`) en ligne de commande, niveau 22, qui bat tout.

**Règle simple** : si l'utilisateur DOIT pouvoir changer la valeur, elle va dans `defaults/`. Si c'est un détail interne (chemin système, correspondance par OS), elle va dans `vars/`.

Ce lab reprend le rôle `webserver` du **lab 58** pour montrer cette différence et la **précédence**. Le cours travaille sur **web1.lab**, le challenge sur **db1.lab**.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Distinguer **`defaults/main.yml`** (surchargeables) de **`vars/main.yml`** (internes).
2. Brancher des **variables aux tâches** via `{{ var_name }}`.
3. Surcharger des variables depuis un **playbook**.
4. Prévoir qui gagne entre `defaults/`, le `vars:` du play, `vars/`, le `vars:` sous `- role:` et `-e`.
5. Utiliser les variables dans un **template Jinja2** (`nginx.conf.j2`).

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING/labs/roles/variables-defaults-vars
```

Les playbooks que vous écrivez dans les exercices se nomment `essai-*.yml`. Git les ignore et `dsoxlab clean` les supprime.

## ⚙️ Arborescence

```text
labs/roles/variables-defaults-vars/
├── playbook.yml          ← démo : utilise les valeurs par défaut, sur web1.lab
├── roles/
│   └── webserver/
│       ├── tasks/main.yml
│       ├── defaults/main.yml    ← surchargeables
│       ├── vars/main.yml        ← internes
│       ├── handlers/main.yml
│       ├── meta/main.yml
│       └── templates/
│           └── nginx.conf.j2    ← template qui CONSOMME les variables
└── challenge/
    ├── README.md
    ├── solution.yml      ← à écrire : votre solution du challenge
    ├── roles/            ← lien vers ../roles
    └── tests/
        └── test_functional.py
```

## 📚 Exercice 1 — Lire `defaults/main.yml`

```bash
cat roles/webserver/defaults/main.yml
```

Comptez les variables. Elles commencent toutes par **`webserver_`**, le nom du rôle, pour ne pas entrer en collision avec celles d'un autre rôle.

🔍 **Observation** : vous en trouvez 8. Elles sont **publiques** : l'utilisateur du rôle peut toutes les redéfinir dans son playbook ou ses `group_vars/`.

## 📚 Exercice 2 — Lire `vars/main.yml`

```bash
cat roles/webserver/vars/main.yml
```

4 variables commencent par un **double underscore** (`__webserver_config_dir`, etc.). C'est une convention : « usage interne, ne pas modifier ».

🔍 **Observation** : ce sont des **chemins système**, qui ne dépendent pas d'un choix de l'utilisateur. Dans `defaults/`, n'importe quel `group_vars/` pourrait les changer et casser le rôle.

## 📚 Exercice 3 — Lire le template `nginx.conf.j2`

```bash
cat roles/webserver/templates/nginx.conf.j2
```

Relevez chaque `{{ ... }}` et notez s'il vient de `defaults/` ou de `vars/`.

🔍 **Observation** : le template consomme **6 variables** :

- `webserver_worker_processes`, `webserver_worker_connections` et `webserver_listen_port`, qui viennent de `defaults/` ;
- `__webserver_log_dir`, `__webserver_pid_file` et `__webserver_html_dir`, qui viennent de `vars/`.

Pour Jinja, ce sont juste des variables. La précédence joue avant, quand Ansible calcule leur valeur.

## 📚 Exercice 4 — Lancer avec les valeurs PAR DÉFAUT

```bash
ansible-playbook playbook.yml
```

Le playbook ne surcharge aucune variable. Le rôle prend `webserver_listen_port: 80` et la page d'accueil par défaut. Vérifiez depuis web1.lab :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab curl -s localhost
```

Vous lisez `<h1>Hello from web1.lab</h1>`. Relancez le playbook : le `PLAY RECAP` affiche `changed=0`.

## 📚 Exercice 5 — Surcharger depuis le playbook

Copiez le playbook de démo :

```bash
cp playbook.yml essai-port.yml
```

Dans `essai-port.yml`, ajoutez sous `- role: webserver` un bloc `vars:` qui fixe `webserver_listen_port` à **8008** et `webserver_index_content` à `"Custom message override"`. Le bloc s'indente au même niveau que `role:`. Lancez `essai-port.yml`, puis interrogez le nouveau port :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab curl -s localhost:8008
```

🔍 **Observation** : la réponse est `Custom message override`. Les valeurs passées à l'appel du rôle ont gagné sur `defaults/main.yml`.

Pourquoi 8008 et pas un port au hasard ? web1.lab tourne avec SELinux en mode `Enforcing`, et nginx ne peut pas écouter sur n'importe quel port. Les ports du web (80, 8008, 8009, 8080, 8443…) passent. Avec 9090 ou 12345, nginx refuse de démarrer : `bind() to 0.0.0.0:9090 failed (13: Permission denied)`. La liste des ports du web se lit avec `sudo semanage port -l | grep http_`.

## 📚 Exercice 6 — Deux syntaxes presque identiques, deux résultats opposés

`vars/main.yml` « protège » les constantes internes du rôle. Contre quoi, exactement ? Faites le pari avant de lancer, puis vérifiez.

Écrivez deux playbooks à partir de `playbook.yml`. Ils surchargent la même variable interne, `__webserver_html_dir`, le dossier où le rôle dépose la page d'accueil. Le rôle crée ce dossier s'il n'existe pas.

- **`essai-cas-a.yml`** : un `vars:` au niveau du **play**, aligné sur `hosts:`, qui fixe `__webserver_html_dir: /srv/cas-a`.
- **`essai-cas-b.yml`** : un `vars:` **sous** `- role: webserver`, comme à l'exercice 5, qui fixe `__webserver_html_dir: /srv/cas-b`.

Lancez les deux, l'un après l'autre, puis regardez où la page d'accueil a atterri :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab ls /srv
```

🔍 **Le résultat** :

| Cas | Ce que c'est | Résultat |
| --- | --- | --- |
| **A** : `vars:` du play | variable de play, niveau 12 | **ignoré** : `vars/` du rôle (15) gagne, `/srv/cas-a` n'existe pas |
| **B** : `vars:` sous `- role:` | variables de l'appel du rôle, appliquées juste après `vars/main.yml` | **appliqué** : la page est dans `/srv/cas-b` |

**La leçon** : `vars/main.yml` protège le rôle contre un `vars:` de play, et contre rien d'autre. Deux crans d'indentation dans le YAML changent la catégorie de la variable.

Après le cas B, `curl -s localhost` répond **403**. nginx sert maintenant `/srv/cas-b`, et ce dossier porte le label SELinux `var_t` au lieu de `httpd_sys_content_t` (comparez avec `ls -Zd /srv/cas-b /usr/share/nginx/html`). Ce n'est pas le sujet du lab : relancez `ansible-playbook playbook.yml` pour revenir à la configuration par défaut.

## 📚 Exercice 7 — Surcharger avec `--extra-vars` (niveau 22, le plus haut)

```bash
ansible-playbook playbook.yml -e webserver_listen_port=8009
```

nginx écoute maintenant sur 8009, sans qu'aucun fichier ait changé. Vérifiez avec `curl -s localhost:8009` sur web1.lab.

`-e` passe aussi au-dessus de `vars/main.yml`. Relancez avec `-e __webserver_html_dir=/srv/cas-c`, puis cherchez la page d'accueil avec `ls /srv` comme à l'exercice 6.

Terminez par `ansible-playbook playbook.yml` pour remettre web1.lab dans son état par défaut.

## 🔍 Observations à noter

- **Idempotence** : un second run de votre solution doit afficher `changed=0`
  partout dans le `PLAY RECAP`. C'est le signal mécanique d'un playbook
  conforme aux bonnes pratiques.
- **FQCN explicite** : préférez toujours `ansible.builtin.<module>` (ou la
  collection appropriée) plutôt que le nom court. `ansible-lint --profile
  production` le vérifie.
- **Reset isolé** : `dsoxlab clean roles-variables-defaults-vars` désinstalle
  nginx sur web1.lab et db1.lab, referme les ports ouverts et supprime vos
  playbooks `essai-*.yml`.

## 🤔 Questions de réflexion

1. Dans quel cas mettre une variable dans `vars/` plutôt que `defaults/` ?

2. Pourquoi préfixer les variables avec le nom du rôle (`webserver_listen_port`) ?

3. Si une même variable est définie dans `host_vars/web1.lab.yml` ET dans `vars:` du play, qui gagne ?

4. Comment **tester l'effet** d'un changement de variable sans relancer le déploiement complet ?

## 🚀 Challenge final

Le challenge ([`challenge/README.md`](challenge/README.md)) demande de **surcharger 3 variables** dans un playbook qui cible `db1.lab` :

- `webserver_listen_port: 8080`
- `webserver_worker_connections: 2048`
- `webserver_index_content: "Custom page from challenge lab 59 on {{ inventory_hostname }}"`

Tests automatisés via `pytest+testinfra` (6 tests) :

```bash
dsoxlab check roles-variables-defaults-vars
```

## 💡 Pour aller plus loin

- **Lire la précédence officielle** : 22 niveaux documentés [ici](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence). Le niveau 20, « role params », désigne les clés posées directement sur l'entrée de rôle (`- role: webserver` suivi de `webserver_listen_port: 8008` au même niveau), pas le `vars:` sous `- role:`.
- **Plusieurs fichiers dans `defaults/`** : sur des rôles complexes, on découpe en `defaults/main.yml`, `defaults/network.yml`, `defaults/security.yml`.
- **`vars/` par distribution** : `vars/RedHat.yml`, `vars/Debian.yml` chargés avec `include_vars: "{{ ansible_os_family }}.yml"`. C'est le schéma courant des rôles multi-distributions.
- **Le lab 60** ajoutera des **handlers** au rôle : des actions déclenchées par `notify:`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer les tests, validez la qualité de votre `challenge/solution.yml`
avec **`ansible-lint`** :

```bash
ansible-lint --profile production challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un
> hook pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
