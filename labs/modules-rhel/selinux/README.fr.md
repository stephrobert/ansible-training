# Lab 45 — Module `selinux:` et booléens SELinux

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

🔗 [**Module SELinux Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-selinux/)

SELinux (Security-Enhanced Linux) est le système de **contrôle d'accès
obligatoire** activé par défaut sur RHEL/AlmaLinux/Rocky en mode `enforcing`.
Trois modules Ansible le gèrent :

- **`ansible.posix.selinux:`** — état global (enforcing / permissive / disabled)
  + politique active.
- **`ansible.posix.seboolean:`** — activer/désactiver des **booléens** SELinux
  (`httpd_can_network_connect`, etc.).
- **`community.general.sefcontext:`** — gérer les **contextes** des fichiers
  (avec `restorecon` pour appliquer).

Ces modules sont dans **`ansible.posix`** et **`community.general`** —
`ansible-galaxy collection install -r requirements.yml --no-deps` (depuis la racine du dépôt).

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Vérifier** l'état SELinux et le mode (enforcing / permissive).
2. **Modifier** un **booléen SELinux** avec persistance.
3. **Définir** un contexte custom sur un dossier (`sefcontext` + `restorecon`).
4. **Comprendre** pourquoi un reboot peut être nécessaire (changement de mode).
5. **Diagnostiquer** un service qui plante "à cause de SELinux".

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
ansible db1.lab -m ping

# Installer les outils Python SELinux (necessaires aux modules)
ansible db1.lab -b -m dnf -a "name=python3-libselinux,policycoreutils-python-utils state=present"

ansible db1.lab -b -m ansible.builtin.file -a "path=/srv/demo state=directory mode=0755"
ansible db1.lab -b -m ansible.builtin.copy -a "dest=/srv/demo/index.html content=demo mode=0644"
```

## 📚 Exercice 1 — Vérifier l'état SELinux

```yaml
---
- name: Demo selinux state
  hosts: db1.lab
  become: true
  tasks:
    - name: Verifier l etat SELinux courant
      ansible.builtin.command: getenforce
      register: enforce
      changed_when: false

    - name: Afficher
      ansible.builtin.debug:
        msg: |
          Mode SELinux : {{ enforce.stdout }}
          selinux : {{ ansible_facts['selinux']['status'] | default('unknown') }}
          policy : {{ ansible_facts['selinux']['type'] | default('unknown') }}
```

🔍 **Observation** : une AlmaLinux installée démarre en `Enforcing`. Sur
db1.lab, vous lisez `Permissive` : le lab a désactivé la protection, et c'est à
vous de la remettre dans le challenge. Les facts
`ansible_facts['selinux']` sont collectés automatiquement (`gather_facts: true`).

**3 modes possibles** :

| Mode | Effet |
|---|---|
| `enforcing` | Contraintes appliquées + violations bloquées (production RHEL) |
| `permissive` | Violations **loguées** mais **pas bloquées** (debug) |
| `disabled` | SELinux complètement désactivé (à éviter en prod) |

## 📚 Exercice 2 — Changer le mode SELinux

Le module `ansible.posix.selinux` change le mode à deux endroits : le fichier
`/etc/selinux/config`, lu au démarrage, et le mode en cours (`setenforce`).

```yaml
- name: Passer en permissive (machine d'essai)
  ansible.posix.selinux:
    policy: targeted
    state: permissive
```

Le mode `disabled` ne suit pas cette règle : le noyau ne peut pas décharger la
politique sans redémarrer. Avant de jouer le playbook suivant, notez ce que
`getenforce` affichera à la fin, et ce que contiendra la ligne `SELINUX=` du
fichier. Ne redémarrez pas db1.lab : la dernière tâche remet le fichier en
`permissive`.

```yaml
---
- name: Que fait state disabled sans redemarrage ?
  hosts: db1.lab
  become: true
  tasks:
    - name: Desactiver SELinux
      ansible.posix.selinux:
        state: disabled
      register: resultat

    - name: Lire le mode en cours et le fichier
      ansible.builtin.shell: getenforce; grep '^SELINUX=' /etc/selinux/config
      register: lecture
      changed_when: false

    - name: Afficher
      ansible.builtin.debug:
        msg: "{{ resultat.msg }} / reboot_required={{ resultat.reboot_required }} / {{ lecture.stdout_lines }}"

    - name: Remettre le fichier en permissive
      ansible.posix.selinux:
        policy: targeted
        state: permissive
```

<details><summary>Réponse</summary>

`getenforce` affiche `Permissive`, le fichier contient `SELINUX=disabled`, et
le module répond `reboot_required=True`. SELinux reste chargé jusqu'au
prochain démarrage : le module se contente de le passer en permissive. C'est
au redémarrage que la machine perdrait sa protection.

</details>

## 📚 Exercice 3 — Booléens SELinux

Les **booléens** SELinux sont des switches qui activent/désactivent des règles
de la politique. Ex : autoriser le serveur web à se connecter au réseau.

> 💡 Les booléens web sont préfixés `httpd_` par héritage historique, mais ils
> ne visent pas le paquet Apache : ils visent le **domaine SELinux `httpd_t`**,
> celui de tous les serveurs web de la politique targeted. nginx y tourne aussi :
> le lab l'a installé sur db1.lab, et
> `ansible db1.lab -b -m ansible.builtin.shell -a "ps -eZ | grep nginx"`
> affiche `system_u:system_r:httpd_t:s0`. Tout ce qui suit s'applique donc à
> nginx, que déploie la formation.

Vous cherchez le booléen qui autorise le serveur web à joindre une **base de
données distante**. Les booléens réseau du serveur web commencent tous par
`httpd_can_network`. Complétez le motif de `select`, jouez les deux tâches,
puis choisissez le booléen dans la liste.

```yaml
- name: Lister les booleens
  ansible.builtin.command: getsebool -a
  register: bools
  changed_when: false

- name: Garder les booleens reseau du serveur web
  ansible.builtin.debug:
    msg: "{{ bools.stdout_lines | select('search', ???) | list }}"
```

<details><summary>Réponse</summary>

```yaml
    msg: "{{ bools.stdout_lines | select('search', '^httpd_can_network') | list }}"
```

Le booléen cherché est `httpd_can_network_connect_db`.
`httpd_can_network_connect`, lui, ouvre toutes les connexions sortantes : il
est plus large que nécessaire pour joindre une base.

</details>

🔍 **Observation** : la politique compte plusieurs centaines de booléens. Les
plus utiles pour le RHCE :

| Booléen | Effet |
|---|---|
| `httpd_can_network_connect` | le serveur web peut faire des connexions sortantes |
| `httpd_can_network_connect_db` | le serveur web peut se connecter à une DB distante |
| `httpd_enable_homedirs` | le serveur web peut servir `~user/public_html/` |
| `nfs_export_all_rw` | NFS export en read-write |
| `samba_enable_home_dirs` | Samba peut partager les homes |

## 📚 Exercice 4 — Modifier un booléen avec persistance

Le booléen `httpd_can_network_connect` doit passer à `true` et le rester
après un redémarrage. Complétez la ligne `persistent`, jouez la tâche, puis
lisez `getsebool httpd_can_network_connect` sur db1.lab.

```yaml
- name: Autoriser le serveur web a se connecter au reseau (persistant)
  ansible.posix.seboolean:
    name: httpd_can_network_connect
    state: true
    persistent: ???
```

<details><summary>Réponse</summary>

```yaml
    persistent: true
```

`getsebool` affiche `httpd_can_network_connect --> on`.

</details>

🔍 **Observation** :

- **Sans `persistent: true`** : changement uniquement **runtime** (perdu au
  reboot, équivalent `setsebool` simple).
- **Avec `persistent: true`** : changement **persisté** dans la politique
  (équivalent `setsebool -P`).

**Pour la production** : **toujours** `persistent: true`. Sans ça, après reboot
le service replante avec les mêmes erreurs SELinux.

## 📚 Exercice 5 — Contextes de fichiers (`sefcontext`)

Pattern fréquent : déployer une app web dans un dossier custom (pas la racine
web par défaut, `/usr/share/nginx/html/` sur RHEL). SELinux refuse au serveur
web de servir des fichiers qui n'ont pas le bon **contexte SELinux**.

Avant de commencer, lisez le contexte actuel du fichier de démonstration :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "ls -Z /srv/demo/index.html"
```

Complétez `target` (le motif qui couvre `/srv/demo` et tout son contenu) et
`setype` (le type des contenus web), puis jouez les deux tâches et relisez le
contexte.

```yaml
- name: Definir le contexte des contenus web pour /srv/demo
  community.general.sefcontext:
    target: ???
    setype: ???
    state: present

- name: Appliquer le contexte (restorecon)
  ansible.builtin.command: restorecon -Rv /srv/demo
  register: restorecon_result
  changed_when: "'relabeled' in restorecon_result.stdout | lower"
```

<details><summary>Réponse</summary>

```yaml
    target: '/srv/demo(/.*)?'
    setype: httpd_sys_content_t
```

Le fichier passe de `var_t` à `httpd_sys_content_t`. `restorecon -v` écrit
`Relabeled …` avec une majuscule : le filtre `lower` permet au test de la
trouver. Au second passage, rien n'est réétiqueté et la tâche répond `ok`.

</details>

🔍 **Observation** :

- **`sefcontext:`** ajoute la règle dans la politique (`semanage fcontext -a -t
  httpd_sys_content_t '/srv/demo(/.*)?'`).
- **`restorecon -R`** applique la règle aux fichiers existants (sinon ils
  gardent leur ancien contexte).

**Convention regex** : `(/.*)?` à la fin pour matcher le dossier ET tous ses
sous-éléments.

## 📚 Exercice 6 — Diagnostiquer une violation SELinux

Le lab a installé et démarré nginx sur db1.lab. Ce playbook publie une page
posée hors de la racine web, la demande, puis lit les refus SELinux.

```yaml
---
- name: Provoquer puis lire un refus SELinux
  hosts: db1.lab
  become: true
  tasks:
    - name: Creer le dossier de la page
      ansible.builtin.file:
        path: /srv/avc
        state: directory
        mode: "0755"

    - name: Deposer la page
      ansible.builtin.copy:
        dest: /srv/avc/page.html
        content: "avc\n"
        mode: "0644"

    - name: Publier /srv/avc sous l adresse /avc/
      ansible.builtin.copy:
        dest: /etc/nginx/default.d/avc.conf
        content: |
          location /avc/ {
              alias /srv/avc/;
          }
        mode: "0644"

    - name: Recharger nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded

    - name: Demander la page
      ansible.builtin.uri:
        url: http://localhost/avc/page.html
        status_code: [200, 403]
      register: page

    - name: Lister les refus SELinux des dix dernieres minutes
      ansible.builtin.command: ausearch --input-logs -m AVC -ts recent
      register: denials
      changed_when: false
      failed_when: denials.rc not in [0, 1]

    - name: Afficher le code HTTP et les refus
      ansible.builtin.debug:
        msg:
          - "HTTP {{ page.status }}"
          - "{{ denials.stdout_lines | select('search', 'avc:') | list }}"
```

Lisez les lignes `avc:` : quelle opération est refusée, à quel processus, sur
quel type de fichier ? La page répond pourtant `200` : pourquoi ? Quel code
répondrait-elle en `enforcing` ?

<details><summary>Réponse</summary>

Les refus portent sur `open`, `read` et `getattr`, pour `comm="nginx"`
(`scontext=…httpd_t`) sur un fichier `tcontext=…var_t`. Chaque ligne finit par
`permissive=1` : SELinux note le refus sans l'appliquer, d'où le `200`. En
`enforcing`, la même requête répond `403`, et le refus est journalisé de la
même façon. Le correctif est celui de l'exercice 5 : une règle `sefcontext`
en `httpd_sys_content_t` sur `/srv/avc(/.*)?`, puis `restorecon`.

</details>

🔍 **Observation** : `ausearch` lit le journal d'audit et ne garde que les
refus (`type=AVC … denied`). `-ts recent` couvre les dix dernières minutes.
Sans refus, il sort en `1` en affichant `<no matches>` : c'est pourquoi la
tâche accepte `0` et `1`, et échoue sur tout autre code. `command` ne passe
pas par un shell : un `|` y serait transmis tel quel à la commande.

L'outil **`audit2allow`** (paquet `policycoreutils-python-utils`) lit ces refus
et propose un module SELinux qui autoriserait exactement ce qui est bloqué :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab 'sudo audit2allow -a -M myapp_local'
```

**Mais** : ne **jamais** `audit2allow -a -M` aveuglément en prod — c'est
souvent une mauvaise idée. Préférer corriger le contexte (`sefcontext`) ou
activer un booléen.

## 📚 Exercice 7 — Le piège : SELinux désactivé pendant le développement

Pattern dangereux observé en prod :

```yaml
# ❌ Mauvaise pratique — desactive SELinux "pour que ca marche"
- ansible.posix.selinux:
    state: disabled
```

🔍 **Risques** :

- **Surface d'attaque augmentée** : SELinux est une couche de défense critique
  contre les exploits.
- **Audit échoué** : RHCE EX294, CIS Benchmark, ANSSI exigent SELinux activé.
- **Drift dev/prod** : le code marche en dev (SELinux off) mais plante en prod
  (SELinux on).

**Bonne pratique** : en production, ne changez pas le mode. Les refus sont
journalisés aussi en `enforcing` : lisez-les avec `ausearch` (exercice 6),
puis corrigez le contexte ou le booléen. Le mode `permissive` se réserve à une
machine d'essai, le temps de relever tous les refus d'un coup avant de revenir
en `enforcing`.

## 🔍 Observations à noter

- **`ansible.posix.selinux:`** = état global (`enforcing`/`permissive`/`disabled`).
- **`ansible.posix.seboolean:`** = booléens — **toujours `persistent: true`** en prod.
- **`community.general.sefcontext:`** + **`restorecon -R`** = contextes de fichiers.
- **Changement vers `disabled`** nécessite un **reboot** pour prendre effet.
- **`policycoreutils-python-utils`** doit être installé sur le managed node.
- **Ne jamais désactiver SELinux** sauf cas critique documenté.

## 🤔 Questions de réflexion

1. Vous déployez une app dans `/opt/myapp/` qui doit être servie par nginx.
   nginx ne peut pas y accéder. Quel pipeline (booléen, sefcontext,
   restorecon) ?

2. Pourquoi `state: permissive` est-il **plus utile** que `state: disabled`
   pour le **debug** ? (indice : violations toujours loguées).

3. Vous voulez **lister tous les contextes** définis sur un dossier. Quelle
   commande shell + quel module Ansible ?

## 🧹 Nettoyer avant le challenge

Le challenge part de zéro : retirez la règle posée sur `/srv/demo`, les
dossiers et la page publiée par nginx, et remettez le booléen à `false`.

```yaml
---
- name: Nettoyer le cours SELinux
  hosts: db1.lab
  become: true
  tasks:
    - name: Retirer la regle de contexte de /srv/demo
      community.general.sefcontext:
        target: '/srv/demo(/.*)?'
        setype: httpd_sys_content_t
        state: absent

    - name: Retirer les dossiers et la page publiee
      ansible.builtin.file:
        path: "{{ item }}"
        state: absent
      loop:
        - /srv/demo
        - /srv/avc
        - /etc/nginx/default.d/avc.conf

    - name: Recharger nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded

    - name: Remettre le booleen a false
      ansible.posix.seboolean:
        name: httpd_can_network_connect
        state: false
        persistent: true
```

Après ce nettoyage, `dsoxlab check modules-rhel-selinux` rend `0 / 100`.

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **`community.general.seport:`** : associer un **port** à un type SELinux.
  Le domaine `httpd_t` n'a le droit de se lier qu'à deux types : `http_port_t`
  (80, 81, 443, 488, 8008, 8009, 8443, 9000) et `http_cache_port_t` (8080,
  8118, 8123, 10001-10010). Tout autre port doit être étiqueté, sinon le bind
  échoue sur « Permission denied ». Attention au piège : **8080 marche déjà
  sans rien faire** (il est dans `http_cache_port_t`), donc ce n'est pas un bon
  exemple. 8888, lui, est vraiment refusé par défaut. Vérifiez la politique de votre machine :
  `semanage port -l | grep -E '^http_(port|cache_port)_t'`.
- **`audit2allow -a`** : générer un **module SELinux custom** depuis les
  violations loguées. Outil de **dépannage** — pas de production aveugle.
- **Multi-policy** : RHEL 10 supporte `targeted` (par défaut) et `mls`
  (Multi-Level Security, secteur défense). Pas dans RHCE.
- **`semanage` CLI** : commande de référence pour explorer la politique
  (`semanage fcontext -l`, `semanage port -l`, `semanage boolean -l`).
- **Lab 44 (firewalld)** : compléter SELinux par les règles réseau pour une
  sécurité défense-en-profondeur.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/modules-rhel/selinux/lab.yml

# Lint de votre solution challenge
ansible-lint labs/modules-rhel/selinux/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/modules-rhel/selinux/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
