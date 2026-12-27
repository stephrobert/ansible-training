# Lab 05 — Plays et tasks (anatomie complète d'un play)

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

🔗 [**Plays et tasks Ansible : anatomie complète, ordre d'exécution, mots-clés**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/playbooks/plays-et-tasks/)

Au lab 04, vous avez écrit un play simple avec juste `tasks:`. Un play peut
avoir **4 sections de tâches**, qu'Ansible exécute toujours dans le même ordre,
quelle que soit leur place dans le fichier. Les handlers notifiés passent à
**trois moments** de cet ordre :

```text
gather_facts → pre_tasks → handlers → roles → tasks → handlers → post_tasks → handlers
```

Chaque section a son rôle :

- **`pre_tasks`** : préparatifs (snapshot, drainer un load balancer, poser un marqueur de début).
- **`roles`** : code factorisé et réutilisable (vu plus tard).
- **`tasks`** : le cœur du déploiement.
- **`post_tasks`** : vérifications post-déploiement (smoke test, marqueur de fin, notification).
- **`handlers`** : tâches **réactives**, déclenchées uniquement si une autre tâche `notify:` (lab 06).

> Les mots-clés de **parallélisme** (`serial:`, `strategy:`, `max_fail_percentage:`) ne sont **pas** abordés ici — ils sont l'objet du [lab 09 — parallélisme et stratégies](../parallelisme-strategies/). Concentrez-vous d'abord sur l'**anatomie d'un play**.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Écrire un play structuré avec **`pre_tasks` + `tasks` + `post_tasks` + `handlers`**.
2. Vérifier l'**ordre d'exécution** réel via des fichiers marqueurs horodatés.
3. Distinguer un handler d'une tâche normale.
4. Comprendre comment `notify:` déclenche un handler — et pourquoi un handler `ok` ne tourne pas.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible webservers -m ansible.builtin.ping
ansible webservers -b -m ansible.builtin.shell -a "rm -f /tmp/predeploy-* /tmp/postdeploy-*"
```

Réponse attendue : 2 `pong`, puis nettoyage des marqueurs d'un éventuel run précédent.

## ⚙️ Arborescence cible

```text
labs/ecrire-code/plays-et-tasks/
├── README.md           ← ce fichier
├── playbook.yml        ← À CRÉER — votre play complet
└── challenge/
    ├── README.md       ← challenge final (déjà présent)
    └── tests/
        └── test_*.py   ← (déjà présent — pytest+testinfra)
```

## 📚 Exercice 1 — `pre_tasks` (marqueur "predeploy")

Créez `labs/ecrire-code/plays-et-tasks/playbook.yml` avec une seule section
pour commencer :

```yaml
---
- name: Deployer nginx avec un play complet
  hosts: webservers
  become: true

  pre_tasks:
    - name: Marqueur predeploy
      ansible.builtin.copy:
        dest: "/tmp/predeploy-{{ inventory_hostname }}.txt"
        content: "predeploy {{ inventory_hostname }}\n"
        mode: "0644"
```

**Lancez** depuis la racine du dépôt :

```bash
ansible-playbook labs/ecrire-code/plays-et-tasks/playbook.yml
```

🔍 **Observation** : la tâche rend `changed` sur web1 et web2. Le contenu du
marqueur est **stable** : ce qui le date, c'est son heure de modification
(`mtime`), posée par le système au moment de l'écriture.

> ⚠️ **Le réflexe à ne pas prendre** : écrire
> `content: "predeploy at {{ ansible_date_time.iso8601 }}"`. `ansible_date_time`
> est un fact : il donne l'heure de la **collecte des facts**, pas celle de la
> tâche, et `ansible.cfg` garde les facts en cache 2 heures. En plus, un contenu
> qui change à chaque passage fait rendre `changed` à `copy:` à chaque fois.

## 📚 Exercice 2 — `tasks` (installer et démarrer nginx)

Ajoutez une section `tasks:` sous `pre_tasks:`, avec cette première tâche :

```yaml
  tasks:
    - name: Installer nginx
      ansible.builtin.dnf:
        name: nginx
        state: present
```

**À vous** : ajoutez deux tâches à la suite.

1. **Démarrer et activer nginx** avec `ansible.builtin.systemd_service` :
   `name: nginx`, `state: started`, `enabled: true`.
2. **Ouvrir http dans firewalld** avec `ansible.posix.firewalld` :
   `service: http`, `permanent: true`, `immediate: true`, `state: enabled`.

Relancez le playbook, puis interrogez nginx sur chaque serveur :

```bash
ansible webservers -m ansible.builtin.uri -a "url=http://localhost"
```

🔍 **Observation** : le marqueur `predeploy` rend `ok` cette fois, car son
contenu n'a pas changé. La réponse de nginx contient `"server": "nginx/1.20.1"` :
nginx annonce sa version à chaque visiteur.

## 📚 Exercice 3 — Un handler pour recharger nginx

Masquer cette version demande une ligne de configuration, puis un rechargement
de nginx. Le rechargement ne doit avoir lieu **que si le fichier change**.
C'est le rôle d'un handler.

Ajoutez cette tâche à la fin de `tasks:` :

```yaml
    - name: Masquer la version de nginx
      ansible.builtin.copy:
        dest: /etc/nginx/conf.d/securite.conf
        content: "server_tokens off;\n"
        mode: "0644"
      notify: Recharger nginx
```

Puis ajoutez la section `handlers:` à la fin du play :

```yaml
  handlers:
    - name: Recharger nginx
      ansible.builtin.systemd_service:
        name: nginx
        state: reloaded
```

Relancez le playbook, puis interrogez nginx à nouveau :

```bash
ansible webservers -m ansible.builtin.uri -a "url=http://localhost"
```

🔍 **Observation** :

- La sortie montre `RUNNING HANDLER [Recharger nginx]` après la dernière tâche
  de `tasks:`. La tâche a changé le fichier, donc le handler tourne.
- La réponse contient maintenant `"server": "nginx"`, sans numéro de version.
- Le `notify:` porte le **nom** du handler : les deux textes doivent être
  identiques.

## 📚 Exercice 4 — `post_tasks` (smoke test et marqueur)

Ajoutez une section `post_tasks:` entre `tasks:` et `handlers:`, avec ce test :

```yaml
  post_tasks:
    - name: Smoke test
      ansible.builtin.uri:
        url: http://localhost
        status_code: 200
```

**À vous** : ajoutez à la suite une tâche qui pose
`/tmp/postdeploy-{{ inventory_hostname }}.txt`, sur le modèle du marqueur
`predeploy` de l'exercice 1.

Relancez le playbook.

🔍 **Observation** : le handler ne tourne pas, car `securite.conf` n'a pas
changé. Les deux tâches de `post_tasks:` passent en dernier. Un smoke test
(un contrôle rapide que le service répond) a sa place ici : il tourne après
les handlers notifiés par `tasks:`, donc sur un nginx déjà rechargé.

## 📚 Exercice 5 — Vérifier l'ordre d'exécution

Comparez l'heure de modification des deux marqueurs sur web1 :

```bash
ansible web1.lab -m ansible.builtin.command -a "stat -c '%y %n' /tmp/predeploy-web1.lab.txt /tmp/postdeploy-web1.lab.txt"
```

🔍 **Observation** : le marqueur `predeploy` est plus ancien que le marqueur
`postdeploy`. La preuve vient de l'heure de modification, pas du contenu des
fichiers, qui ne change jamais. C'est ce que compare le test du challenge.

**À vous** : supprimez les deux marqueurs sur web1 avec le module
`ansible.builtin.file` (`state=absent`, avec `-b`), relancez le playbook et
refaites la comparaison. L'ordre se vérifie sur une seule exécution :
`predeploy` reste plus ancien.

## 📚 Exercice 6 — Idempotence, et le handler entre deux sections

Relancez le playbook sans rien changer.

🔍 **Observation** : `PLAY RECAP` affiche `changed=0` sur les deux serveurs,
et aucune ligne `RUNNING HANDLER` n'apparaît.

**À vous** : changez `off` en `on` dans le `content:` de la tâche
`Masquer la version de nginx`, relancez, et repérez où apparaît
`RUNNING HANDLER [Recharger nginx]` dans la sortie. Vérifiez la réponse de
nginx avec la commande de l'exercice 3, puis remettez `off` et relancez.

🔍 **Observation** : le handler tourne **après la dernière tâche de `tasks:`
et avant le smoke test** de `post_tasks:`. Avec `on`, la version revient
dans la réponse (`nginx/1.20.1`).

## 🔍 Observations à noter

- Ordre d'exécution **garanti** : `gather_facts` → `pre_tasks` → handlers → `roles` et `tasks` → handlers → `post_tasks` → handlers.
- Les **handlers** notifiés passent à ces trois moments. Pour les lancer plus tôt : `meta: flush_handlers` (lab 06).
- Un handler ne tourne **que si la tâche qui le notifie rend `changed`**, jamais sur `ok`.
- Le `notify:` de `Masquer la version de nginx` ne recharge nginx **que si `securite.conf` change**. Relancer le playbook ne recharge rien.

## 🤔 Questions de réflexion

1. Que se passe-t-il si la tâche `Masquer la version de nginx` échoue ? Le handler est-il déclenché ? Les `post_tasks` tournent-ils ?

2. Vous voulez recharger nginx **au milieu de `tasks:`**, avant une tâche qui a besoin de la nouvelle configuration. Quel mécanisme Ansible utilise-t-on ? (Indice : `meta: flush_handlers`, lab 06.)

3. Pourquoi le smoke test (`uri:` dans `post_tasks`) tournerait-il **avant** le reload du handler si on l'avait mis dans `tasks:` au lieu de `post_tasks:` ?

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) reproduit le pattern `pre_tasks` / `tasks` / `post_tasks` / `handlers` sur `db1.lab`, avec nginx comme dans ce cours : ce qui change, c'est l'hôte, pas le logiciel. Validez-le avec :

```bash
dsoxlab check ecrire-code-plays-et-tasks
```

## 💡 Pour aller plus loin

- **`meta: flush_handlers`** : forcer le déclenchement immédiat des handlers en attente, sans attendre la fin de la section. Voir le [lab 06 — handlers](../handlers/).
- **`pre_tasks` défensif** : un `pre_tasks` qui appelle un endpoint `/health` interne et qui échoue **avant** la moindre modif — pattern classique en production.
- **Parallélisme et rolling updates** : `serial:`, `strategy:`, `max_fail_percentage:` sont introduits dans le [lab 09](../parallelisme-strategies/).

## 🔍 Linter avec `ansible-lint`

Avant de lancer la validation, contrôlez la qualité de votre `playbook.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/ecrire-code/plays-et-tasks/playbook.yml

# Lint de votre solution challenge
ansible-lint labs/ecrire-code/plays-et-tasks/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/ecrire-code/plays-et-tasks/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.

## 🧹 Nettoyage

Retirez ce que le cours a posé sur web1 et web2 :

```bash
ansible webservers -b -m ansible.builtin.shell -a "rm -f /tmp/predeploy-* /tmp/postdeploy-* /etc/nginx/conf.d/securite.conf"
ansible webservers -b -m ansible.posix.firewalld -a "service=http permanent=true immediate=true state=disabled"
ansible webservers -b -m ansible.builtin.dnf -a "name=nginx state=absent"
```
